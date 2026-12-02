#!/usr/bin/env python3
"""Hermetic unit and browser regression tests for helper scripts bundled in T4HD3R/skills."""

from __future__ import annotations

import importlib.util
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

REPO_ROOT = Path(__file__).resolve().parent.parent
SKILLS_DIR = REPO_ROOT / "skills"


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


pr_publish = load_module("pr_publish", SKILLS_DIR / "create-pull-request" / "scripts" / "pr_publish.py")
read_session = load_module("read_session", SKILLS_DIR / "another-guy" / "scripts" / "read_session.py")
validate_repo_mod = load_module("validate_repo", REPO_ROOT / "scripts" / "validate_repo.py")
PR_CHECK_PATH = SKILLS_DIR / "create-pull-request" / "scripts" / "pr_check.py"
REBASE_PREFLIGHT_PATH = SKILLS_DIR / "create-pull-request" / "scripts" / "rebase_preflight.sh"
DOM_RULER_PATH = SKILLS_DIR / "polish-my-product" / "scripts" / "dom-ruler-audit.js"


class PrCheckTests(unittest.TestCase):
    def _run_check(
        self,
        title: str,
        body: str,
        branch: str = "",
        convention: str = "",
        repo_dir: str = "",
    ) -> subprocess.CompletedProcess[str]:
        with tempfile.TemporaryDirectory() as td:
            t_file = Path(td) / "title.txt"
            b_file = Path(td) / "body.md"
            t_file.write_text(title, encoding="utf-8")
            b_file.write_text(body, encoding="utf-8")
            cmd = [sys.executable, "-B", str(PR_CHECK_PATH), "--title-file", str(t_file), "--body-file", str(b_file)]
            if branch:
                cmd.extend(["--branch", branch])
            if convention:
                cmd.extend(["--convention", convention])
            if repo_dir:
                cmd.extend(["--repo-dir", repo_dir])
            return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")

    def test_universal_defaults_allow_normal_titles_and_common_branches(self) -> None:
        r_plain = self._run_check(
            "Add rate limiting to login endpoint",
            "Adds IP rate limiting to `/api/login`.",
            branch="feature/login-rate-limit",
        )
        self.assertEqual(r_plain.returncode, 0, r_plain.stdout + r_plain.stderr)

        r_en = self._run_check("feat(api/auth): add OAuth PKCE flow", "**TL;DR**: Adds PKCE.", branch="feat/oauth-pkce")
        self.assertEqual(r_en.returncode, 0, r_en.stdout + r_en.stderr)

        r_zh = self._run_check("feat(定价): 支持阶梯折扣计算", "**TL;DR**: 支持阶梯折扣。", branch="bugfix/ENG-142-login")
        self.assertEqual(r_zh.returncode, 0, r_zh.stdout + r_zh.stderr)

        r_ticket = self._run_check("[PROJ-9] Resolve narrow card overflow", "Summary text", branch="PROJ-9/card-wrap")
        self.assertEqual(r_ticket.returncode, 0, r_ticket.stdout + r_ticket.stderr)

    def test_rejects_placeholders_long_titles_protected_and_invalid_branches(self) -> None:
        r_todo = self._run_check("fix(core): handle edge case", "TODO: fill details later")
        self.assertNotEqual(r_todo.returncode, 0)

        r_long = self._run_check("feat(core): " + "a" * 95, "Valid body")
        self.assertNotEqual(r_long.returncode, 0)

        for bad_branch in ("main", "master", "develop", "dev", "release/1.2", "bad..branch", "has space", "trailing/"):
            r_branch = self._run_check("Valid title", "Valid body", branch=bad_branch)
            self.assertNotEqual(r_branch.returncode, 0, f"Expected failure for branch '{bad_branch}'")

        r_empty_scope = self._run_check("feat(   ): empty scope", "Valid body")
        self.assertNotEqual(r_empty_scope.returncode, 0)

    def test_conventional_strict_and_auto_repo_detection(self) -> None:
        r_strict_fail = self._run_check("Add rate limiting", "Valid body", convention="conventional")
        self.assertNotEqual(r_strict_fail.returncode, 0)

        r_strict_ok = self._run_check("feat(auth): add rate limiting", "Valid body", convention="conventional")
        self.assertEqual(r_strict_ok.returncode, 0, r_strict_ok.stdout + r_strict_ok.stderr)

        r_style_ok = self._run_check("style(ui): align billing card spacing", "Valid body", convention="conventional")
        self.assertEqual(r_style_ok.returncode, 0, r_style_ok.stdout + r_style_ok.stderr)

        with tempfile.TemporaryDirectory() as td:
            conv_repo = Path(td) / "conv"
            free_repo = Path(td) / "free"
            for repo, msgs in (
                (conv_repo, ["feat: init", "fix(api): guard timeout", "docs: update readme"]),
                (free_repo, ["Initial commit", "Add login page", "Update docs"]),
            ):
                repo.mkdir()
                subprocess.run(["git", "-C", str(repo), "init"], check=True, capture_output=True)
                subprocess.run(["git", "-C", str(repo), "config", "user.name", "Test Dev"], check=True)
                subprocess.run(["git", "-C", str(repo), "config", "user.email", "dev@example.com"], check=True)
                for idx, msg in enumerate(msgs):
                    (repo / f"f{idx}.txt").write_text(msg, encoding="utf-8")
                    subprocess.run(["git", "-C", str(repo), "add", "."], check=True)
                    subprocess.run(["git", "-C", str(repo), "commit", "-m", msg], check=True, capture_output=True)

            r_conv_warn = self._run_check("Add rate limiting", "Valid body", convention="auto", repo_dir=str(conv_repo))
            self.assertEqual(r_conv_warn.returncode, 0)
            self.assertIn("WARN:", r_conv_warn.stdout)

            r_free_ok = self._run_check("Add rate limiting", "Valid body", convention="auto", repo_dir=str(free_repo))
            self.assertEqual(r_free_ok.returncode, 0)
            self.assertNotIn("WARN:", r_free_ok.stdout)


class PrPublishTests(unittest.TestCase):
    def test_wrap_and_merge_pr_body_preserves_real_coderabbit_copilot_and_manual_blocks(self) -> None:
        wrapped = pr_publish.wrap_user_body("Initial concise summary")
        self.assertTrue(wrapped.startswith(pr_publish.USER_MARKER_START))
        self.assertTrue(wrapped.endswith(pr_publish.USER_MARKER_END))
        # Wrapping an already-wrapped body must not nest duplicate markers
        self.assertEqual(pr_publish.wrap_user_body(wrapped), wrapped)

        existing = (
            f"{wrapped}\n\n"
            "<!-- This is an auto-generated comment: release notes by coderabbit.ai -->\n"
            "## Summary by CodeRabbit\n"
            "- Added billing webhook retry guard.\n"
            "<!-- end of auto-generated comment: release notes by coderabbit.ai -->\n\n"
            "<!-- copilot:summary -->\n"
            "### Copilot Summary\n"
            "Summarized diff.\n\n"
            "- [x] QA screenshot verified by author on GitHub Web\n"
        )
        merged = pr_publish.merge_pr_body(existing, "Updated concise summary")
        self.assertIn("Updated concise summary", merged)
        self.assertNotIn("Initial concise summary", merged)
        self.assertIn("release notes by coderabbit.ai", merged)
        self.assertIn("### Copilot Summary", merged)
        self.assertIn("QA screenshot verified by author on GitHub Web", merged)
        self.assertTrue(pr_publish._has_external_content(merged))

    def test_merge_pr_body_fail_closed_on_unmanaged_or_malformed(self) -> None:
        unmanaged_with_bots = (
            "Old summary\n\n"
            "<!-- This is an auto-generated comment: release notes by coderabbit.ai -->\n"
            "## Summary by CodeRabbit\n"
        )
        with self.assertRaises(ValueError) as ctx:
            pr_publish.merge_pr_body(unmanaged_with_bots, "Fresh summary")
        self.assertIn("--force-replace", str(ctx.exception))

        # Explicit force_replace upgrades unmanaged body to managed markers
        forced = pr_publish.merge_pr_body(unmanaged_with_bots, "Fresh summary", force_replace=True)
        self.assertEqual(forced, pr_publish.wrap_user_body("Fresh summary"))
        self.assertFalse(pr_publish._has_external_content(forced))

        # Empty or identical unmanaged bodies upgrade safely without force_replace
        self.assertEqual(pr_publish.merge_pr_body("", "First body"), pr_publish.wrap_user_body("First body"))
        self.assertEqual(
            pr_publish.merge_pr_body("Same body\r\n", "Same body"),
            pr_publish.wrap_user_body("Same body"),
        )

        # Malformed or reversed markers always fail closed even with force_replace
        reversed_markers = "<!-- user-pr-body:end -->\nOld\n<!-- user-pr-body:start -->"
        with self.assertRaises(ValueError):
            pr_publish.merge_pr_body(reversed_markers, "Should not overwrite", force_replace=True)

        dangling_start = "<!-- user-pr-body:start -->\nOld without end"
        with self.assertRaises(ValueError):
            pr_publish.merge_pr_body(dangling_start, "Should not overwrite", force_replace=True)

    def test_parse_remote_url_github_ghe_and_ssh_alias(self) -> None:
        clean_env = {k: v for k, v in os.environ.items() if k != "GH_HOST"}
        with mock.patch.dict(os.environ, clean_env, clear=True):
            with mock.patch.object(pr_publish, "_resolve_ssh_hostname", side_effect=lambda h: "github.com" if h == "github-work" else h):
                self.assertEqual(pr_publish.parse_remote_url("git@github.com:org/repo.git")["platform"], "github")
                aliased = pr_publish.parse_remote_url("git@github-work:org/repo.git")
                self.assertEqual(aliased["platform"], "github")
                self.assertEqual(aliased["host"], "github.com")
                self.assertEqual((aliased["owner"], aliased["repo"]), ("org", "repo"))
                self.assertEqual(
                    pr_publish.parse_remote_url(
                        "https://ghe.internal.example/org/repo.git", hostname_override="ghe.internal.example"
                    )["host"],
                    "ghe.internal.example",
                )
                with self.assertRaises(ValueError):
                    pr_publish.parse_remote_url("git@gitlab.com:org/repo.git")
                with self.assertRaises(ValueError):
                    pr_publish.parse_remote_url("https://bitbucket.org/org/repo.git")
                with self.assertRaises(ValueError):
                    pr_publish.parse_remote_url("https://selfhosted.example.com/org/repo.git")

        with mock.patch.dict(os.environ, {**clean_env, "GH_HOST": "ghe.corp.example"}, clear=True):
            parsed = pr_publish.parse_remote_url("git@ghe.corp.example:team/app.git")
            self.assertEqual(parsed["platform"], "github")
            self.assertEqual(parsed["host"], "ghe.corp.example")

    def test_publish_github_wraps_created_body_and_honors_force_replace(self) -> None:
        calls: list[list[str]] = []
        written_bodies: list[str] = []
        live_pr: dict[str, object] | None = None

        def fake_run_gh(args: list[str], repo_dir: str, host: str = "") -> subprocess.CompletedProcess[str]:
            calls.append(args)
            if args[:2] == ["auth", "status"]:
                return subprocess.CompletedProcess(args, 0, stdout="ok", stderr="")
            if args[:2] == ["pr", "view"]:
                if live_pr is None:
                    return subprocess.CompletedProcess(args, 1, stdout="", stderr="no pull requests found for branch")
                return subprocess.CompletedProcess(args, 0, stdout=json.dumps(live_pr), stderr="")
            if args[:2] in (["pr", "create"], ["pr", "edit"]):
                body_file = Path(args[args.index("--body-file") + 1])
                written_bodies.append(body_file.read_text(encoding="utf-8"))
                out = "https://github.com/upstream-org/app/pull/42\n" if args[1] == "create" else ""
                return subprocess.CompletedProcess(args, 0, stdout=out, stderr="")
            raise AssertionError(f"Unexpected gh args: {args}")

        info = {"platform": "github", "host": "github.com", "owner": "upstream-org", "repo": "app", "scheme": ""}
        with mock.patch.object(pr_publish, "run_gh", side_effect=fake_run_gh):
            res = pr_publish.publish_github(
                ".", info, "main", "feat/demo", "feat: demo", "Body text", draft=False, dry_run=False, check_only=False
            )
            self.assertEqual(res["action"], "created")
            self.assertEqual(written_bodies[-1], pr_publish.wrap_user_body("Body text"))

            # Simulate CodeRabbit appending real release notes outside markers, then updating PR
            live_pr = {
                "number": 42,
                "url": "https://github.com/upstream-org/app/pull/42",
                "state": "OPEN",
                "title": "feat: demo",
                "body": (
                    written_bodies[-1]
                    + "\n\n<!-- This is an auto-generated comment: release notes by coderabbit.ai -->\nBot notes\n"
                ),
            }
            upd = pr_publish.publish_github(
                ".", info, "main", "feat/demo", "feat: demo v2", "Body v2", draft=False, dry_run=False, check_only=False
            )
            self.assertEqual(upd["action"], "updated")
            self.assertTrue(upd["preserved_external_content"])
            self.assertIn("Body v2", written_bodies[-1])
            self.assertIn("release notes by coderabbit.ai", written_bodies[-1])

            # Simulate an unmanaged legacy PR without markers -> fail closed unless force_replace=True
            live_pr["body"] = "Legacy hand-written description\n\n## Summary by CodeRabbit\nKeep me"
            with self.assertRaises(ValueError):
                pr_publish.publish_github(
                    ".", info, "main", "feat/demo", "feat: demo v3", "Body v3", draft=False, dry_run=False, check_only=False
                )
            forced = pr_publish.publish_github(
                ".",
                info,
                "main",
                "feat/demo",
                "feat: demo v3",
                "Body v3",
                draft=False,
                dry_run=False,
                check_only=False,
                force_replace=True,
            )
            self.assertEqual(forced["action"], "updated")
            self.assertFalse(forced["preserved_external_content"])
            self.assertEqual(written_bodies[-1], pr_publish.wrap_user_body("Body v3"))

        view_call = next(c for c in calls if c[:2] == ["pr", "view"])
        create_call = next(c for c in calls if c[:2] == ["pr", "create"])
        self.assertIn("-R", view_call)
        self.assertIn("upstream-org/app", view_call)
        self.assertIn("-R", create_call)
        self.assertIn("upstream-org/app", create_call)


class AnotherGuySessionTests(unittest.TestCase):
    def test_secret_redaction_slim_structural_and_no_false_positives(self) -> None:
        # Assemble synthetic secret fixtures dynamically so push-protection scanners never see raw literals.
        aws_key = "AKIA" + "IOSFODNN7EXAMPLE"
        slack_tok = "-".join(["xoxb", "123456789012", "1234567890123", "abcdefghijklmnopqrstuvwx"])
        stripe_key = "sk_" + "live_" + "51AbCdEfGhIjKlMnOpQrStUvWxYz"
        google_key = "AIza" + "SyDaGmWKa4JsXZ-HjGw7ISLn_3namBGewQe"
        jwt_tok = ".".join(
            [
                "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9",
                "eyJzdWIiOiIxMjM0NTY3ODkwIn0",
                "dozjgNryP4J3jVmNHl0w5N_XgL0n3I9PlFUP0THsR8U",
            ]
        )
        openai_key = "sk-" + "proj-" + "1234567890abcdefghij"
        gh_tok = "ghp_" + "1234567890abcdefghijklmn"
        raw = "\n".join(
            [
                f"AWS={aws_key}",
                f"SLACK={slack_tok}",
                f"STRIPE={stripe_key}",
                f"GOOGLE={google_key}",
                f"JWT={jwt_tok}",
                "DB=postgres://admin:秘密Pass123@db.internal:5432/app",
                "REDIS=redis://:MyRedisPass123@127.0.0.1:6379/0",
                "REDISS=rediss://:TopSecretRedisSSL@cache.example.com:6380/0.",
                "MONGO=mongodb+srv://root:p@ss!99@cluster.example.net/prod?retryWrites=true",
                "SSH_NO_PW=ssh://git@github.com/org/repo.git",
                "HANDLE_URL=https://example.com/@alice/post",
                "DATABASE_PASSWORD=supersecretdbpass",
                'export MYSQL_PASSWORD="quoted secret with spaces"',
                f"OPENAI={openai_key}",
                f"GH={gh_tok}",
                "Authorization: Bearer abcdefghijklmnopqrstuvwx",
                "Cookie: session_id=opaque_cookie_998877",
                "X-API-Key: opaque_header_secret_12345",
                "-----BEGIN PRIVATE KEY-----\nSECRETKEY\n-----END PRIVATE KEY-----",
                "PWD=/Users/user/some-long-workspace-directory-name",
                "sessionId: rollout-2026-12-01T10-00-00-abc12345",
                "bypass: normal_value",
                "docker run -u 1000:1000 alpine",
            ]
        )
        clean, engine = read_session.redact_secrets_with_meta(raw, use_gitleaks=False)
        self.assertEqual(engine, "built-in")
        for leaked in (
            aws_key,
            slack_tok[:16],
            stripe_key[:16],
            google_key[:16],
            jwt_tok[:24],
            "秘密Pass123",
            "MyRedisPass123",
            "TopSecretRedisSSL",
            "p@ss!99",
            "supersecretdbpass",
            "quoted secret with spaces",
            openai_key[:16],
            gh_tok[:14],
            "abcdefghijklmnopqrstuvwx",
            "opaque_cookie_998877",
            "opaque_header_secret_12345",
            "SECRETKEY",
        ):
            self.assertNotIn(leaked, clean, f"Failed to redact {leaked} in:\n{clean}")

        self.assertIn("postgres://admin:[REDACTED]@db.internal:5432/app", clean)
        self.assertIn("redis://:[REDACTED]@127.0.0.1:6379/0", clean)
        self.assertIn("rediss://:[REDACTED]@cache.example.com:6380/0.", clean)
        self.assertIn("mongodb+srv://root:[REDACTED]@cluster.example.net/prod?retryWrites=true", clean)
        self.assertIn("ssh://git@github.com/org/repo.git", clean)
        self.assertIn("https://example.com/@alice/post", clean)
        self.assertIn("PWD=/Users/user/some-long-workspace-directory-name", clean)
        self.assertIn("sessionId: rollout-2026-12-01T10-00-00-abc12345", clean)
        self.assertIn("bypass: normal_value", clean)
        self.assertIn("docker run -u 1000:1000 alpine", clean)

    def test_optional_gitleaks_layer_and_honest_digest_header(self) -> None:
        custom_secret = "vendor_custom_opaque_9988776655"

        def fake_gitleaks_run(cmd, **kwargs):
            report_path = Path(cmd[cmd.index("--report-path") + 1])
            report_path.write_text(json.dumps([{"Secret": custom_secret}]), encoding="utf-8")
            return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="")

        with mock.patch.object(read_session.shutil, "which", return_value="/usr/local/bin/gitleaks"):
            with mock.patch.object(read_session.subprocess, "run", side_effect=fake_gitleaks_run):
                redacted, engine = read_session.redact_secrets_with_meta(f"note: {custom_secret}")
        self.assertEqual(engine, "built-in + gitleaks")
        self.assertNotIn(custom_secret, redacted)
        self.assertIn("[REDACTED_GITLEAKS]", redacted)

        digest = read_session.format_digest(
            {
                "harness": "generic",
                "id": "demo",
                "cwd": "/tmp",
                "path": "/tmp/demo.md",
                "redaction_engine": "built-in + gitleaks",
                "turns": [("EXCERPT", "hello")],
                "files": [],
            }
        )
        self.assertIn("built-in + gitleaks", digest)
        self.assertIn("Best-Effort Redacted", digest)

    def test_cwd_dot_resolution_and_no_cross_project_leak(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            home = Path(td)
            proj_a = home / "project-a"
            proj_b = home / "project-b"
            proj_a.mkdir()
            proj_b.mkdir()

            sess_dir = home / ".claude" / "projects" / "demo"
            sess_dir.mkdir(parents=True)
            sess_a = sess_dir / "sess-a.jsonl"
            sess_a.write_text(
                json.dumps(
                    {
                        "type": "user",
                        "sessionId": "claude-a",
                        "cwd": str(proj_a),
                        "message": {"role": "user", "content": "Work on project A"},
                    }
                )
                + "\n",
                encoding="utf-8",
            )

            prev_cwd = os.getcwd()
            try:
                os.chdir(proj_a)
                with mock.patch.object(Path, "home", return_value=home):
                    found_dot = read_session.discover_sessions(harness="claude", cwd_filter=".", limit=5)
                    self.assertEqual(len(found_dot), 1)
                    self.assertEqual(found_dot[0]["id"], "claude-a")
                    kind, path = read_session.resolve_target_session("claude", "", ".")
                    self.assertEqual(kind, "claude")
                    self.assertEqual(path, sess_a)

                # In project B (no matching session), --cwd . MUST fail closed rather than leaking project A
                os.chdir(proj_b)
                with mock.patch.object(Path, "home", return_value=home):
                    found_b = read_session.discover_sessions(harness="claude", cwd_filter=".", limit=5)
                    self.assertEqual(found_b, [])
                    with self.assertRaises(FileNotFoundError):
                        read_session.resolve_target_session("claude", "", ".")

                # A session started in a parent directory (e.g. $HOME) MUST NOT leak into a child project,
                # while a session at a Git repo root SHOULD match a subdirectory inside the same Git repo.
                sess_parent = sess_dir / "sess-parent.jsonl"
                sess_parent.write_text(
                    json.dumps(
                        {
                            "type": "user",
                            "sessionId": "claude-parent",
                            "cwd": str(home),
                            "message": {"role": "user", "content": "Unrelated home session"},
                        }
                    )
                    + "\n",
                    encoding="utf-8",
                )
                git_repo = home / "git-repo"
                pkg_web = git_repo / "packages" / "web"
                pkg_api = git_repo / "packages" / "api"
                pkg_web.mkdir(parents=True)
                pkg_api.mkdir(parents=True)
                subprocess.run(["git", "-C", str(git_repo), "init"], check=True, capture_output=True)
                sess_repo = sess_dir / "sess-repo.jsonl"
                sess_repo.write_text(
                    json.dumps(
                        {
                            "type": "user",
                            "sessionId": "claude-repo-root",
                            "cwd": str(git_repo),
                            "message": {"role": "user", "content": "Repo root session"},
                        }
                    )
                    + "\n",
                    encoding="utf-8",
                )
                sess_api = sess_dir / "sess-api.jsonl"
                sess_api.write_text(
                    json.dumps(
                        {
                            "type": "user",
                            "sessionId": "claude-pkg-api",
                            "cwd": str(pkg_api),
                            "message": {"role": "user", "content": "API package session"},
                        }
                    )
                    + "\n",
                    encoding="utf-8",
                )

                with mock.patch.object(Path, "home", return_value=home):
                    self.assertEqual(read_session.discover_sessions(harness="claude", cwd_filter=str(proj_b), limit=5), [])
                    web_matches = read_session.discover_sessions(harness="claude", cwd_filter=str(pkg_web), limit=5)
                    self.assertEqual([m["id"] for m in web_matches], ["claude-repo-root"])
                    # Running in a non-Git parent directory (e.g. home) MUST NOT pull in child project sessions.
                    parent_matches = read_session.discover_sessions(harness="claude", cwd_filter=str(home), limit=5)
                    self.assertEqual([m["id"] for m in parent_matches], ["claude-parent"])
                    # Inside a Git repo root, descendant package sessions remain discoverable.
                    repo_matches = read_session.discover_sessions(harness="claude", cwd_filter=str(git_repo), limit=5)
                    self.assertEqual({m["id"] for m in repo_matches}, {"claude-repo-root", "claude-pkg-api"})
            finally:
                os.chdir(prev_cwd)

    def test_discover_sessions_scans_past_80_other_repo_sessions(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            home = Path(td)
            target_proj = home / "target-repo"
            other_proj = home / "other-repo"
            target_proj.mkdir()
            other_proj.mkdir()

            sess_dir = home / ".claude" / "projects" / "many"
            sess_dir.mkdir(parents=True)

            older = sess_dir / "target.jsonl"
            older.write_text(
                json.dumps(
                    {
                        "type": "user",
                        "sessionId": "target-sess",
                        "cwd": str(target_proj),
                        "message": {"role": "user", "content": "Resume target repo"},
                    }
                )
                + "\n",
                encoding="utf-8",
            )
            os.utime(older, (1_700_000_000, 1_700_000_000))

            for idx in range(95):
                p = sess_dir / f"other-{idx:03d}.jsonl"
                p.write_text(
                    json.dumps(
                        {
                            "type": "user",
                            "sessionId": f"other-{idx}",
                            "cwd": str(other_proj),
                            "message": {"role": "user", "content": f"Other work {idx}"},
                        }
                    )
                    + "\n",
                    encoding="utf-8",
                )
                ts = 1_700_000_100 + idx
                os.utime(p, (ts, ts))

            with mock.patch.object(Path, "home", return_value=home):
                kind, path = read_session.resolve_target_session("claude", "", str(target_proj))
            self.assertEqual(kind, "claude")
            self.assertEqual(path, older)

    def test_extract_claude_synthetic(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "sess.jsonl"
            lines = [
                json.dumps({"type": "user", "sessionId": "c-1", "cwd": td, "message": {"role": "user", "content": "Fix login bug"}}),
                json.dumps(
                    {
                        "type": "assistant",
                        "sessionId": "c-1",
                        "cwd": td,
                        "message": {
                            "role": "assistant",
                            "content": [
                                {"type": "thinking", "thinking": "internal thought"},
                                {"type": "tool_use", "name": "edit_file", "input": {"file_path": "src/auth.ts"}},
                                {"type": "text", "text": "Fixed token refresh race condition."},
                            ],
                        },
                    }
                ),
            ]
            p.write_text("\n".join(lines) + "\n", encoding="utf-8")
            res = read_session.extract_claude(p, max_turns=10, max_chars=500)
            self.assertEqual(res["id"], "c-1")
            self.assertEqual(res["files"], ["src/auth.ts"])
            self.assertEqual(res["turns"], [("USER", "Fix login bug"), ("ASSISTANT", "Fixed token refresh race condition.")])

    def test_extract_codex_synthetic_including_apply_patch(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "rollout.jsonl"
            patch_body = (
                "*** Begin Patch\n"
                "*** Update File: src/nav.tsx\n"
                "@@\n-old\n+new\n"
                "*** Add File: tests/nav.test.tsx\n"
                "+test()\n"
                "*** End Patch\n"
            )
            lines = [
                json.dumps({"type": "session_meta", "payload": {"id": "cx-1", "cwd": td}}),
                json.dumps(
                    {
                        "type": "response_item",
                        "payload": {
                            "type": "message",
                            "role": "user",
                            "content": [
                                {"type": "input_text", "text": "# AGENTS.md instructions\nboilerplate"},
                                {"type": "input_text", "text": "<environment_context>\nignore\n</environment_context>"},
                                {"type": "input_text", "text": "Align sidebar icons"},
                            ],
                        },
                    }
                ),
                json.dumps(
                    {
                        "type": "response_item",
                        "payload": {
                            "type": "custom_tool_call",
                            "name": "apply_patch",
                            "input": patch_body,
                        },
                    }
                ),
                json.dumps(
                    {
                        "type": "response_item",
                        "payload": {
                            "type": "message",
                            "role": "assistant",
                            "content": [{"type": "output_text", "text": "Unified 20px icon slots."}],
                        },
                    }
                ),
            ]
            p.write_text("\n".join(lines) + "\n", encoding="utf-8")
            res = read_session.extract_codex(p, max_turns=10, max_chars=500)
            self.assertEqual(res["id"], "cx-1")
            self.assertEqual(res["files"], ["src/nav.tsx", "tests/nav.test.tsx"])
            self.assertEqual(res["turns"], [("USER", "Align sidebar icons"), ("ASSISTANT", "Unified 20px icon slots.")])

    def test_branch_isolated_relay_and_write_relay_across_worktrees(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            non_git = root / "plain"
            non_git.mkdir()
            res_plain = read_session.resolve_relay_path(str(non_git))
            self.assertFalse(res_plain["is_git"])
            self.assertTrue(res_plain["latest"].endswith("latest.md"))

            git_dir = root / "repo"
            git_dir.mkdir()
            subprocess.run(["git", "-C", str(git_dir), "init"], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(git_dir), "config", "user.name", "Test Dev"], check=True)
            subprocess.run(["git", "-C", str(git_dir), "config", "user.email", "dev@example.com"], check=True)
            (git_dir / "README.md").write_text("init\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(git_dir), "add", "."], check=True)
            subprocess.run(["git", "-C", str(git_dir), "commit", "-m", "chore: init"], check=True, capture_output=True)

            wt_alpha = root / "wt-alpha"
            wt_beta = root / "wt-beta"
            subprocess.run(["git", "-C", str(git_dir), "worktree", "add", "-b", "feat/alpha", str(wt_alpha)], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(git_dir), "worktree", "add", "-b", "feat/beta", str(wt_beta)], check=True, capture_output=True)

            # Seed a legacy latest.md to verify read-only discovery without overwriting it
            legacy_file = git_dir / ".git" / "another-guy" / "latest.md"
            legacy_file.parent.mkdir(parents=True, exist_ok=True)
            legacy_file.write_text("# Legacy relay\n", encoding="utf-8")

            w_alpha = read_session.write_relay_packet(str(wt_alpha), "# Alpha relay\nNext: finish alpha\n")
            w_beta = read_session.write_relay_packet(str(wt_beta), "# Beta relay\nNext: finish beta\n")

            self.assertNotEqual(w_alpha["path"], w_beta["path"])
            self.assertEqual(w_alpha["branch"], "feat/alpha")
            self.assertEqual(w_beta["branch"], "feat/beta")
            self.assertIn("branches", w_alpha["path"])
            self.assertTrue(Path(w_alpha["path"]).is_file())
            self.assertTrue(Path(w_beta["path"]).is_file())
            self.assertTrue(Path(w_alpha["archive"]).is_file())
            self.assertTrue(Path(w_beta["archive"]).is_file())
            self.assertIn("Alpha relay", Path(w_alpha["path"]).read_text(encoding="utf-8"))
            self.assertIn("Beta relay", Path(w_beta["path"]).read_text(encoding="utf-8"))
            self.assertEqual(legacy_file.read_text(encoding="utf-8"), "# Legacy relay\n")

            info_alpha = read_session.resolve_relay_path(str(wt_alpha))
            self.assertTrue(info_alpha["exists"])
            self.assertEqual(info_alpha["legacy_latest"], str(legacy_file.resolve()))
            self.assertIn(str(Path(w_beta["path"]).resolve()), [str(Path(p).resolve()) for p in info_alpha["other_relays"]])

            # Git working trees remain completely clean
            for wt in (git_dir, wt_alpha, wt_beta):
                st = subprocess.run(["git", "-C", str(wt), "status", "--porcelain"], check=True, capture_output=True, text=True)
                self.assertEqual(st.stdout.strip(), "")

    def test_extract_and_discover_codex_zst_archive(self) -> None:
        zstd_bin = shutil.which("zstd")
        has_stdlib_zstd = getattr(read_session, "_stdlib_zstd", None) is not None
        if not zstd_bin and not has_stdlib_zstd:
            self.skipTest("neither zstd CLI nor Python 3.14 compression.zstd available")

        with tempfile.TemporaryDirectory() as td:
            home = Path(td)
            arch_dir = home / ".codex" / "archived_sessions"
            arch_dir.mkdir(parents=True)
            zst_path = arch_dir / "rollout-2026-11-30T10-00-00-cx-zst-99.jsonl.zst"
            raw_jsonl = arch_dir / "tmp.jsonl"
            lines = [
                json.dumps({"type": "session_meta", "payload": {"id": "cx-zst-99", "cwd": str(home / "proj")}}),
                json.dumps(
                    {
                        "type": "response_item",
                        "payload": {
                            "type": "message",
                            "role": "user",
                            "content": [
                                {"type": "input_text", "text": "<permissions instructions>hidden</permissions instructions>"},
                                {"type": "input_text", "text": "<turn_aborted>ignore</turn_aborted>"},
                                {"type": "input_text", "text": "Audit PR with key " + "sk-" + "proj-" + "1234567890abcdefghij"},
                            ],
                        },
                    }
                ),
                json.dumps(
                    {
                        "type": "response_item",
                        "payload": {
                            "type": "function_call",
                            "arguments": json.dumps({"file_path": "src/app.ts"}),
                        },
                    }
                ),
                json.dumps(
                    {
                        "type": "response_item",
                        "payload": {
                            "type": "message",
                            "role": "assistant",
                            "content": [{"type": "output_text", "text": "Audited root cause cleanly."}],
                        },
                    }
                ),
            ]
            payload = ("\n".join(lines) + "\n").encode("utf-8")
            if has_stdlib_zstd:
                with read_session._stdlib_zstd.open(zst_path, "wb") as fh:  # type: ignore[attr-defined]
                    fh.write(payload)
            else:
                raw_jsonl.write_bytes(payload)
                subprocess.run([zstd_bin, "-q", str(raw_jsonl), "-o", str(zst_path)], check=True)
                raw_jsonl.unlink()

            self.assertEqual(read_session.detect_file_harness(zst_path), "codex")
            res = read_session.extract_codex(zst_path, max_turns=10, max_chars=500)
            self.assertEqual(res["id"], "cx-zst-99")
            self.assertEqual(res["files"], ["src/app.ts"])
            self.assertEqual(res["turns"][0][0], "USER")
            self.assertIn("[REDACTED_KEY]", res["turns"][0][1])
            self.assertNotIn("1234567890abcdefghij", res["turns"][0][1])
            self.assertEqual(res["turns"][1], ("ASSISTANT", "Audited root cause cleanly."))

            with mock.patch.object(Path, "home", return_value=home):
                found = read_session.discover_sessions(harness="codex", cwd_filter=str(home / "proj"), limit=5)
            self.assertEqual(len(found), 1)
            self.assertEqual(found[0]["id"], "cx-zst-99")
            self.assertIn("Audit PR with key [REDACTED_KEY]", found[0]["preview"])


class RebasePreflightTests(unittest.TestCase):
    def test_help_unknown_option_unborn_and_detached_head(self) -> None:
        bash = shutil.which("bash")
        if not bash or sys.platform == "win32":
            self.skipTest("POSIX bash test skipped on Windows")

        r_help = subprocess.run([bash, str(REBASE_PREFLIGHT_PATH), "--help"], capture_output=True, text=True)
        self.assertEqual(r_help.returncode, 0, r_help.stdout + r_help.stderr)
        self.assertIn("Usage: rebase_preflight.sh", r_help.stdout)

        r_bad = subprocess.run([bash, str(REBASE_PREFLIGHT_PATH), "--unknown"], capture_output=True, text=True)
        self.assertEqual(r_bad.returncode, 1)
        self.assertIn("Unknown option", r_bad.stderr)

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            origin = root / "origin.git"
            unborn = root / "unborn"
            subprocess.run(["git", "init", "--bare", str(origin)], check=True, capture_output=True)
            unborn.mkdir()
            subprocess.run(["git", "-C", str(unborn), "init"], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(unborn), "remote", "add", "origin", str(origin)], check=True)

            r_unborn = subprocess.run([bash, str(REBASE_PREFLIGHT_PATH), str(unborn)], capture_output=True, text=True)
            self.assertEqual(r_unborn.returncode, 1)
            self.assertIn("unborn HEAD", r_unborn.stdout)
            self.assertNotIn("ambiguous argument", r_unborn.stderr)

            subprocess.run(["git", "-C", str(unborn), "config", "user.name", "Test Dev"], check=True)
            subprocess.run(["git", "-C", str(unborn), "config", "user.email", "dev@example.com"], check=True)
            (unborn / "a.txt").write_text("hi\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(unborn), "add", "."], check=True)
            subprocess.run(["git", "-C", str(unborn), "commit", "-m", "init"], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(unborn), "checkout", "--detach", "HEAD"], check=True, capture_output=True)

            r_detached = subprocess.run([bash, str(REBASE_PREFLIGHT_PATH), str(unborn)], capture_output=True, text=True)
            self.assertEqual(r_detached.returncode, 1)
            self.assertIn("Detached HEAD", r_detached.stdout)

            for protected in ("develop", "dev"):
                subprocess.run(["git", "-C", str(unborn), "checkout", "-B", protected], check=True, capture_output=True)
                r_prot = subprocess.run([bash, str(REBASE_PREFLIGHT_PATH), str(unborn)], capture_output=True, text=True)
                self.assertEqual(r_prot.returncode, 1)
                self.assertIn("shared branch", r_prot.stdout)

    def test_rebase_preflight_outputs_english_and_detects_conflict(self) -> None:
        bash = shutil.which("bash")
        if not bash or sys.platform == "win32":
            self.skipTest("POSIX bash test skipped on Windows")

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            origin = root / "origin.git"
            work = root / "work"
            subprocess.run(["git", "init", "--bare", str(origin)], check=True, capture_output=True)
            subprocess.run(["git", "clone", str(origin), str(work)], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(work), "config", "user.name", "Test Dev"], check=True)
            subprocess.run(["git", "-C", str(work), "config", "user.email", "dev@example.com"], check=True)
            subprocess.run(["git", "-C", str(work), "checkout", "-b", "main"], check=True, capture_output=True)

            target = work / "app.txt"
            target.write_text("line1\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(work), "add", "app.txt"], check=True)
            subprocess.run(["git", "-C", str(work), "commit", "-m", "chore: init"], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(work), "push", "-u", "origin", "main"], check=True, capture_output=True)

            # Create feature branch and modify app.txt
            subprocess.run(["git", "-C", str(work), "checkout", "-b", "feat/demo"], check=True, capture_output=True)
            target.write_text("feature change\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(work), "commit", "-am", "feat: feature change"], check=True, capture_output=True)
            feat_head = subprocess.run(
                ["git", "-C", str(work), "rev-parse", "HEAD"], check=True, capture_output=True, text=True
            ).stdout.strip()

            # Advance main with conflicting edit and push
            subprocess.run(["git", "-C", str(work), "checkout", "main"], check=True, capture_output=True)
            target.write_text("main change\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(work), "commit", "-am", "fix: main change"], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(work), "push", "origin", "main"], check=True, capture_output=True)

            subprocess.run(["git", "-C", str(work), "checkout", "feat/demo"], check=True, capture_output=True)
            res = subprocess.run(
                [bash, str(REBASE_PREFLIGHT_PATH), str(work), "origin", "origin/main"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(res.returncode, 2, res.stdout + res.stderr)
            self.assertIn("Status: conflicts detected", res.stdout)
            self.assertIn("Current branch untouched", res.stdout)
            # Confirm branch HEAD did not move
            after_head = subprocess.run(
                ["git", "-C", str(work), "rev-parse", "HEAD"], check=True, capture_output=True, text=True
            ).stdout.strip()
            self.assertEqual(feat_head, after_head)

    def test_rebase_preflight_handles_non_ascii_conflict_paths(self) -> None:
        bash = shutil.which("bash")
        if not bash or sys.platform == "win32":
            self.skipTest("POSIX bash test skipped on Windows")

        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            origin = root / "origin.git"
            work = root / "work"
            subprocess.run(["git", "init", "--bare", str(origin)], check=True, capture_output=True)
            subprocess.run(["git", "clone", str(origin), str(work)], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(work), "config", "user.name", "Test Dev"], check=True)
            subprocess.run(["git", "-C", str(work), "config", "user.email", "dev@example.com"], check=True)
            subprocess.run(["git", "-C", str(work), "checkout", "-b", "main"], check=True, capture_output=True)

            doc = work / "文档" / "说明.md"
            doc.parent.mkdir(parents=True)
            doc.write_text("初始内容\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(work), "add", "."], check=True)
            subprocess.run(["git", "-C", str(work), "commit", "-m", "chore: init unicode doc"], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(work), "push", "-u", "origin", "main"], check=True, capture_output=True)

            subprocess.run(["git", "-C", str(work), "checkout", "-b", "feat/zh-doc"], check=True, capture_output=True)
            doc.write_text("分支修改\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(work), "commit", "-am", "feat: update zh doc"], check=True, capture_output=True)

            subprocess.run(["git", "-C", str(work), "checkout", "main"], check=True, capture_output=True)
            doc.write_text("主分支修改\n", encoding="utf-8")
            subprocess.run(["git", "-C", str(work), "commit", "-am", "fix: main zh doc"], check=True, capture_output=True)
            subprocess.run(["git", "-C", str(work), "push", "origin", "main"], check=True, capture_output=True)

            subprocess.run(["git", "-C", str(work), "checkout", "feat/zh-doc"], check=True, capture_output=True)
            res = subprocess.run(
                [bash, str(REBASE_PREFLIGHT_PATH), str(work), "origin", "origin/main"],
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            self.assertEqual(res.returncode, 2, res.stdout + res.stderr)
            self.assertIn("- 文档/说明.md", res.stdout)
            self.assertIn("Conflict type: UU (both modified)", res.stdout)
            self.assertIn("feat: update zh doc", res.stdout)
            self.assertIn("fix: main zh doc", res.stdout)


class RepoValidatorTests(unittest.TestCase):
    def test_real_repo_passes_validation(self) -> None:
        errors = validate_repo_mod.validate_repo(REPO_ROOT)
        self.assertEqual(errors, [])

    def test_privacy_hygiene_and_manifest_parity_failures(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            shutil.copytree(
                REPO_ROOT / "skills",
                root / "skills",
                ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo"),
            )
            shutil.copytree(REPO_ROOT / ".claude-plugin", root / ".claude-plugin")
            shutil.copytree(REPO_ROOT / ".codex-plugin", root / ".codex-plugin")
            shutil.copytree(REPO_ROOT / ".agents", root / ".agents")
            if (REPO_ROOT / "assets").is_dir():
                shutil.copytree(REPO_ROOT / "assets", root / "assets")
            if (REPO_ROOT / "examples").is_dir():
                shutil.copytree(REPO_ROOT / "examples", root / "examples")
            for fn in ("plugin.json", "skills.sh.json", "README.md", "README.zh-CN.md", "CONTRIBUTING.md", "AGENTS.md", "LICENSE", "CHANGELOG.md"):
                shutil.copy2(REPO_ROOT / fn, root / fn)

            self.assertEqual(validate_repo_mod.validate_repo(root), [])

            # Inject a leaked user home path and token literal
            readme = root / "README.md"
            sample_aws = "AKIA" + "IOSFODNN7EXAMPLE"
            readme.write_text(
                readme.read_text(encoding="utf-8") + f"\n/Users/realdeveloper/secret\n{sample_aws}\n",
                encoding="utf-8",
            )
            # Break Codex marketplace parity, root plugin name, version parity, compatibility, and LF endings
            codex_plug = root / ".codex-plugin" / "plugin.json"
            data = json.loads(codex_plug.read_text(encoding="utf-8"))
            data["name"] = "mismatched-name"
            data["version"] = "9.9.9"
            codex_plug.write_text(json.dumps(data), encoding="utf-8")

            root_plug = root / "plugin.json"
            rdata = json.loads(root_plug.read_text(encoding="utf-8"))
            rdata["name"] = "wrong-root-name"
            root_plug.write_text(json.dumps(rdata), encoding="utf-8")

            ship_skill = root / "skills" / "ship-it" / "SKILL.md"
            ship_text = "\n".join(
                ln for ln in ship_skill.read_text(encoding="utf-8").splitlines()
                if not ln.startswith("compatibility:") and "Requires git and your project" not in ln
            )
            ship_skill.write_bytes((ship_text + "\r\n").encode("utf-8"))

            errs = validate_repo_mod.validate_repo(root)
            joined = "\n".join(errs)
            self.assertIn("hardcoded OS user home path", joined)
            self.assertIn("unredacted AWS access key literal", joined)
            self.assertIn("Plugin name mismatch: .claude-plugin/plugin.json", joined)
            self.assertIn("Plugin name mismatch: plugin.json", joined)
            self.assertIn("Version mismatch across manifests and skills", joined)
            self.assertIn("missing frontmatter 'compatibility'", joined)
            self.assertIn("skills/ship-it/SKILL.md: contains CRLF; expected LF.", joined)


def _find_chrome_binary() -> str | None:
    candidates = [
        "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
        "/Applications/Chromium.app/Contents/MacOS/Chromium",
        shutil.which("google-chrome"),
        shutil.which("chromium"),
        shutil.which("chromium-browser"),
    ]
    for cand in candidates:
        if cand and os.path.isfile(cand) and os.access(cand, os.X_OK):
            return cand
    return None


def _pick_free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return int(s.getsockname()[1])


class DomRulerTests(unittest.TestCase):
    def test_node_syntax_if_available(self) -> None:
        node = shutil.which("node")
        if not node:
            self.skipTest("node not installed")
        proc = subprocess.run([node, "--check", str(DOM_RULER_PATH)], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)

    def test_dom_ruler_in_headless_chrome_if_available(self) -> None:
        node = shutil.which("node")
        chrome = _find_chrome_binary()
        if not node or not chrome or sys.platform == "win32":
            self.skipTest("node + local Chrome/Chromium required for browser regression test")

        # Require Node 22+ built-in WebSocket and fetch.
        ver = subprocess.run([node, "-e", "console.log(typeof WebSocket, typeof fetch)"], capture_output=True, text=True)
        if "function function" not in ver.stdout:
            self.skipTest("Node built-in WebSocket/fetch not available")

        port = _pick_free_port()
        with tempfile.TemporaryDirectory() as td:
            root = Path(td)
            messy_html = root / "messy.html"
            messy_html.write_text(
                """<!doctype html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<style>
  body { margin: 0; font-family: sans-serif; display: flex; }
  aside { width: 64px; background: #f4f4f5; padding: 16px 0; display: flex; flex-direction: column; align-items: center; gap: 16px; }
  aside svg { width: 20px; height: 20px; display: block; }
  aside svg.drifted { transform: translateX(4px); }
  main { flex: 1; padding: 24px; }
  .card-a { width: 260px; padding: 16px; background: #fff; border: 1px solid #ddd; border-radius: 12px; margin-bottom: 12px; }
  .card-b { width: 260px; padding: 16px; background: #fff; border: 1px solid #ddd; border-radius: 12px; margin-left: 3px; margin-bottom: 12px; }
  .bad-outer { padding: 12px; border-radius: 12px; border: 1px solid #ccc; width: 260px; margin-bottom: 12px; }
  .bad-inner { padding: 12px; border-radius: 12px; background: #eef; }
  .good-outer { padding: 12px; border-radius: 25px; border: 1px solid #ccc; width: 260px; margin-bottom: 12px; }
  .good-inner { padding: 12px; border-radius: 12px; background: #efe; }
  .wide { width: 460px; background: #fee; padding: 8px; }
</style></head>
<body>
  <aside>
    <svg viewBox="0 0 20 20"><circle cx="10" cy="10" r="8"/></svg>
    <svg viewBox="0 0 20 20"><circle cx="10" cy="10" r="8"/></svg>
    <svg class="drifted" viewBox="0 0 20 20"><circle cx="10" cy="10" r="8"/></svg>
    <svg viewBox="0 0 20 20"><circle cx="10" cy="10" r="8"/></svg>
  </aside>
  <main>
    <div class="card-a">Card A</div>
    <div class="card-b">Card B</div>
    <div class="bad-outer"><div class="bad-inner">Bad</div></div>
    <div class="good-outer"><div class="good-inner">Good</div></div>
    <div class="wide">Wide overflow</div>
    <a href="#x"><button type="button">Nested</button></a>
    <input type="text" name="missing" />
    <input type="text" name="ok" placeholder="Search" />
  </main>
</body></html>""",
                encoding="utf-8",
            )
            clean_html = root / "clean.html"
            clean_html.write_text(
                """<!doctype html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<style>
  * { box-sizing: border-box; }
  body { margin: 0; font-family: sans-serif; display: flex; }
  aside { width: 56px; padding: 12px 0; }
  .group { display: flex; flex-direction: column; align-items: center; gap: 12px; }
  .group a { display: flex; width: 24px; height: 24px; align-items: center; justify-content: center; }
  .group svg { width: 18px; height: 18px; }
  main { flex: 1; padding: 16px; min-width: 0; }
  .card { width: 100%; padding: 12px; border: 1px solid #ddd; border-radius: 25px; margin-bottom: 12px; }
  .inner { padding: 12px; border-radius: 12px; background: #f8f8f8; }
  pre { border-radius: 6px; padding: 16px; background: #f6f8fa; overflow-x: auto; }
  pre code { border-radius: 6px; background: transparent; }
</style></head>
<body>
  <aside><div class="group">
    <a href="#1"><svg viewBox="0 0 20 20"><circle cx="10" cy="10" r="8"/></svg></a>
    <a href="#2"><svg viewBox="0 0 20 20"><circle cx="10" cy="10" r="8"/></svg></a>
    <a href="#3"><svg viewBox="0 0 20 20"><circle cx="10" cy="10" r="8"/></svg></a>
  </div></aside>
  <main>
    <div class="card"><div class="inner">Aligned 1</div></div>
    <div class="card"><div class="inner">Aligned 2</div></div>
    <pre><code>console.log("no false positive on transparent code");</code></pre>
    <input type="text" placeholder="Filter items..." />
  </main>
</body></html>""",
                encoding="utf-8",
            )
            radii_only_html = root / "radii-only.html"
            radii_only_html.write_text(
                """<!doctype html>
<html><head><meta charset="utf-8"><style>
  .outer { border-radius: 12px; padding: 16px; background: #eee; width: 300px; }
  .inner { border-radius: 12px; padding: 12px; background: #fff; }
</style></head><body><div class="outer"><div class="inner">Non-concentric only</div></div></body></html>""",
                encoding="utf-8",
            )
            nearmiss_only_html = root / "nearmiss-only.html"
            nearmiss_only_html.write_text(
                """<!doctype html>
<html><head><meta charset="utf-8"><style>
  h1 { margin-left: 20px; }
  .box { margin-left: 23px; width: 200px; height: 60px; background: #eee; }
</style></head><body><h1>Title</h1><div class="box">Near miss 3px</div></body></html>""",
                encoding="utf-8",
            )
            advisory_only_html = root / "advisory-only.html"
            advisory_only_html.write_text(
                """<!doctype html>
<html><head><meta charset="utf-8"></head><body>
  <form><label for="n">Name</label><input id="n" type="text" /></form>
</body></html>""",
                encoding="utf-8",
            )
            realistic_clean_html = root / "realistic-clean.html"
            realistic_clean_html.write_text(
                """<!doctype html>
<html><head><meta charset="utf-8"><style>
  * { box-sizing: border-box; }
  body { margin: 0; font-family: system-ui, sans-serif; display: flex; background: #f8fafc; }
  aside { width: 220px; padding: 16px; background: #fff; }
  aside ul { list-style: none; margin: 0; padding: 0; }
  aside li { display: flex; align-items: center; gap: 8px; padding: 6px 8px; }
  aside li.child { padding-left: 24px; }
  aside svg { width: 16px; height: 16px; flex-shrink: 0; }
  main { flex: 1; max-width: 960px; margin: 0 auto; padding: 32px; }
  .hero { text-align: center; margin-bottom: 32px; }
  h1 { display: inline-block; margin: 0 auto; font-size: 36px; width: 414px; }
  .grid { display: grid; grid-template-columns: repeat(2, 1fr); gap: 16px; }
  .card { background: #fff; border: 1px solid #e2e8f0; border-radius: 16px; padding: 16px; }
  .badge { display: inline-block; background: #eff6ff; color: #1d4ed8; border-radius: 9999px; padding: 2px 10px; font-size: 12px; }
  .cta { display: inline-block; margin-top: 12px; background: #0f172a; color: #fff; border-radius: 8px; padding: 8px 14px; border: 0; }
</style></head>
<body>
  <aside><ul>
    <li><svg viewBox="0 0 20 20"><circle cx="10" cy="10" r="8"/></svg><span>Overview</span></li>
    <li><svg viewBox="0 0 20 20"><circle cx="10" cy="10" r="8"/></svg><span>Projects</span></li>
    <li class="child"><svg viewBox="0 0 20 20"><circle cx="10" cy="10" r="8"/></svg><span>Web App</span></li>
    <li class="child"><svg viewBox="0 0 20 20"><circle cx="10" cy="10" r="8"/></svg><span>API</span></li>
  </ul></aside>
  <main>
    <div class="hero"><h1>Clean Production Page</h1></div>
    <div class="grid">
      <div class="card">
        <span class="badge">Active</span>
        <p>Standard card with pill badge and small CTA button.</p>
        <button class="cta" type="button">Open</button>
      </div>
      <div class="card">
        <span class="badge">Ready</span>
        <p>Second aligned card.</p>
        <button class="cta" type="button">Inspect</button>
      </div>
    </div>
  </main>
</body></html>""",
                encoding="utf-8",
            )
            framed_bad_banner_html = root / "framed-bad-banner.html"
            framed_bad_banner_html.write_text(
                """<!doctype html>
<html><head><meta charset="utf-8"><style>
  * { box-sizing: border-box; }
  .card { width: 320px; padding: 12px; border: 1px solid #ddd; border-radius: 12px; background: #fff; }
  .banner { width: 100%; height: 120px; border-radius: 12px; background: #dbeafe; margin-bottom: 12px; }
</style></head><body>
  <div class="card"><div class="banner">Framed media</div><p>Body text</p></div>
</body></html>""",
                encoding="utf-8",
            )
            full_width_nearmiss_html = root / "full-width-nearmiss.html"
            full_width_nearmiss_html.write_text(
                """<!doctype html>
<html><head><meta charset="utf-8"><style>
  * { box-sizing: border-box; }
  body { margin: 0; font-family: sans-serif; }
  main { width: 960px; padding: 24px; }
  .billing-card { width: 100%; padding: 16px; background: #fff; border: 1px solid #ddd; margin-bottom: 12px; }
  .billing-card-drifted { width: calc(100% - 4px); margin-left: 4px; padding: 16px; background: #fff; border: 1px solid #ddd; }
</style></head><body>
  <main>
    <section class="billing-card">Plan details</section>
    <section class="billing-card-drifted">Payment method</section>
  </main>
</body></html>""",
                encoding="utf-8",
            )
            min_width_overflow_html = root / "min-width-overflow.html"
            min_width_overflow_html.write_text(
                """<!doctype html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>
  * { box-sizing: border-box; }
  body { margin: 0; font-family: sans-serif; }
  main { padding: 16px; }
  .panel { border: 1px solid #ddd; padding: 12px; }
  .matrix { min-width: 640px; background: #f9fafb; padding: 8px; }
  .row { display: flex; justify-content: space-between; padding: 4px 0; }
</style></head><body>
  <main>
    <section class="panel">
      <div class="matrix" data-testid="billing-matrix">
        <div class="row"><span>Invoice #1042</span><span>$49.00</span></div>
      </div>
    </section>
  </main>
</body></html>""",
                encoding="utf-8",
            )
            cascaded_overflow_html = root / "cascaded-overflow.html"
            cascaded_overflow_html.write_text(
                """<!doctype html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>
  * { box-sizing: border-box; }
  body { margin: 0; font-family: sans-serif; }
  .board { width: 640px; background: #fff; padding: 12px; }
  .card { width: 600px; background: #f4f4f5; margin-bottom: 8px; padding: 8px; }
  .line { width: 580px; height: 12px; background: #ddd; margin-bottom: 6px; }
</style></head><body>
  <div class="board">
    <div class="card"><div class="line"></div><div class="line"></div></div>
    <div class="card"><div class="line"></div></div>
  </div>
</body></html>""",
                encoding="utf-8",
            )
            document_overflow_html = root / "document-overflow.html"
            document_overflow_html.write_text(
                """<!doctype html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>
  html, body { margin: 0; }
  body { width: 390px; font-family: sans-serif; }
  body::after { content: ""; display: block; width: 400px; height: 1px; }
  main { padding: 16px; }
</style></head><body>
  <main><h1>Fixed page</h1><p>No element box crosses the viewport.</p></main>
</body></html>""",
                encoding="utf-8",
            )
            html_min_overflow_html = root / "html-min-overflow.html"
            html_min_overflow_html.write_text(
                """<!doctype html>
<html><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><style>
  html { min-width: 400px; }
  body { margin: 0; width: 390px; font-family: sans-serif; }
  main { padding: 16px; }
</style></head><body>
  <main><h1>Fixed page</h1><p>The document element itself is the wide box.</p></main>
</body></html>""",
                encoding="utf-8",
            )
            runner = root / "runner.js"
            runner.write_text(
                """
const fs = require('fs');
const { spawn } = require('child_process');
const [chromePath, rulerPath, messyUrl, cleanUrl, radiiUrl, nearmissUrl, advisoryUrl, realisticUrl, framedUrl, fullWidthNearMissUrl, minWidthOverflowUrl, cascadedUrl, documentOverflowUrl, htmlMinUrl, portStr, profDir] = process.argv.slice(2);
const port = Number(portStr);
const rulerCode = fs.readFileSync(rulerPath, 'utf8');
const chrome = spawn(chromePath, [
  '--headless=new', '--no-sandbox', '--disable-gpu', '--disable-dev-shm-usage',
  `--remote-debugging-port=${port}`, `--user-data-dir=${profDir}`,
  '--no-first-run', '--no-default-browser-check', 'about:blank'
], { stdio: 'ignore' });

async function waitCdp() {
  for (let i = 0; i < 100; i++) {
    try {
      const r = await fetch(`http://127.0.0.1:${port}/json/list`);
      if (r.ok) {
        const p = (await r.json()).find(t => t.type === 'page' && t.webSocketDebuggerUrl);
        if (p) return p.webSocketDebuggerUrl;
      }
    } catch {}
    await new Promise(r => setTimeout(r, 200));
  }
  throw new Error('Chrome CDP did not start');
}
function clientOf(wsUrl) {
  return new Promise((res, rej) => {
    const ws = new WebSocket(wsUrl);
    let id = 0; const m = new Map();
    ws.onopen = () => res({
      send(method, params = {}) {
        return new Promise((a, b) => { const c = ++id; m.set(c, { a, b }); ws.send(JSON.stringify({ id: c, method, params })); });
      },
      close() { ws.close(); }
    });
    ws.onerror = rej;
    ws.onmessage = e => { const d = JSON.parse(e.data); if (d.id && m.has(d.id)) { const { a, b } = m.get(d.id); m.delete(d.id); d.error ? b(d.error) : a(d.result); } };
  });
}
function stopChrome() {
  return new Promise(resolve => {
    if (chrome.exitCode !== null) return resolve();
    const timer = setTimeout(() => { try { chrome.kill('SIGKILL'); } catch {} resolve(); }, 3000);
    chrome.once('exit', () => { clearTimeout(timer); resolve(); });
    try { chrome.kill('SIGTERM'); } catch { clearTimeout(timer); resolve(); }
  });
}
(async () => {
  try {
    const c = await clientOf(await waitCdp());
    await c.send('Page.enable');
    const runOne = async (url, width, height, mobile) => {
      await c.send('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: mobile ? 2 : 1, mobile });
      await c.send('Page.navigate', { url });
      await new Promise(r => setTimeout(r, 600));
      const res = await c.send('Runtime.evaluate', { expression: rulerCode, returnByValue: true, awaitPromise: true });
      if (res.exceptionDetails) throw new Error(JSON.stringify(res.exceptionDetails));
      return res.result.value;
    };
    const out = {
      messyMobile: await runOne(messyUrl, 390, 844, true),
      cleanMobile: await runOne(cleanUrl, 390, 844, true),
      radiiOnly: await runOne(radiiUrl, 1280, 800, false),
      nearmissOnly: await runOne(nearmissUrl, 1280, 800, false),
      advisoryOnly: await runOne(advisoryUrl, 1280, 800, false),
      realisticClean: await runOne(realisticUrl, 1280, 800, false),
      framedBadBanner: await runOne(framedUrl, 1280, 800, false),
      fullWidthNearMiss: await runOne(fullWidthNearMissUrl, 1280, 800, false),
      minWidthOverflow: await runOne(minWidthOverflowUrl, 390, 844, true),
      cascadedOverflow: await runOne(cascadedUrl, 390, 844, true),
      documentOverflow: await runOne(documentOverflowUrl, 390, 844, true),
      htmlMinOverflow: await runOne(htmlMinUrl, 390, 844, true),
    };
    console.log(JSON.stringify(out));
    c.close();
  } finally {
    await stopChrome();
  }
})();
""",
                encoding="utf-8",
            )
            proc = subprocess.run(
                [
                    node,
                    str(runner),
                    chrome,
                    str(DOM_RULER_PATH),
                    messy_html.as_uri(),
                    clean_html.as_uri(),
                    radii_only_html.as_uri(),
                    nearmiss_only_html.as_uri(),
                    advisory_only_html.as_uri(),
                    realistic_clean_html.as_uri(),
                    framed_bad_banner_html.as_uri(),
                    full_width_nearmiss_html.as_uri(),
                    min_width_overflow_html.as_uri(),
                    cascaded_overflow_html.as_uri(),
                    document_overflow_html.as_uri(),
                    html_min_overflow_html.as_uri(),
                    str(port),
                    str(root / "prof"),
                ],
                capture_output=True,
                text=True,
                timeout=60,
            )
            self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)
            payload = json.loads(proc.stdout)

            mm = payload["messyMobile"]
            self.assertFalse(mm["pass"], mm)
            self.assertGreaterEqual(mm["blockingFailureCount"], 5, mm)
            self.assertEqual(mm["advisoryWarningCount"], 1, mm)
            self.assertTrue(mm["viewport"]["hasHorizontalOverflow"], mm["viewport"])
            self.assertEqual(mm["viewport"]["width"], 390, mm["viewport"])
            self.assertGreaterEqual(mm["summary"]["horizontalOverflowCount"], 1, mm)
            self.assertEqual(mm["summary"]["verticalIconAxisMismatchCount"], 1, mm)
            self.assertGreaterEqual(mm["summary"]["leadingEdgeNearMissCount"], 1, mm)
            self.assertEqual(mm["summary"]["nonConcentricRadiiCount"], 1, mm)
            self.assertEqual(mm["summary"]["nestedInteractiveCount"], 1, mm)
            self.assertEqual(mm["summary"]["missingPlaceholderCount"], 1, mm)

            cm = payload["cleanMobile"]
            self.assertTrue(cm["pass"], cm)
            self.assertEqual(cm["blockingFailureCount"], 0, cm)
            self.assertEqual(cm["advisoryWarningCount"], 0, cm)
            self.assertFalse(cm["viewport"]["hasHorizontalOverflow"], cm["viewport"])
            for k, v in cm["summary"].items():
                self.assertEqual(v, 0, f"Unexpected non-zero {k} on clean page: {cm}")

            ro = payload["radiiOnly"]
            self.assertFalse(ro["pass"], ro)
            self.assertEqual(ro["blockingFailureCount"], 1, ro)
            self.assertEqual(ro["advisoryWarningCount"], 0, ro)
            self.assertEqual(ro["summary"]["nonConcentricRadiiCount"], 1, ro)

            nm = payload["nearmissOnly"]
            self.assertFalse(nm["pass"], nm)
            self.assertEqual(nm["blockingFailureCount"], 1, nm)
            self.assertEqual(nm["advisoryWarningCount"], 0, nm)
            self.assertEqual(nm["summary"]["leadingEdgeNearMissCount"], 1, nm)

            ao = payload["advisoryOnly"]
            self.assertTrue(ao["pass"], ao)
            self.assertEqual(ao["blockingFailureCount"], 0, ao)
            self.assertEqual(ao["advisoryWarningCount"], 1, ao)
            self.assertEqual(ao["summary"]["missingPlaceholderCount"], 1, ao)

            rc = payload["realisticClean"]
            self.assertTrue(rc["pass"], rc)
            self.assertEqual(rc["blockingFailureCount"], 0, rc)
            self.assertEqual(rc["summary"]["nonConcentricRadiiCount"], 0, rc)
            self.assertEqual(rc["summary"]["leadingEdgeNearMissCount"], 0, rc)
            self.assertEqual(rc["summary"]["verticalIconAxisMismatchCount"], 0, rc)

            fb = payload["framedBadBanner"]
            self.assertFalse(fb["pass"], fb)
            self.assertEqual(fb["summary"]["nonConcentricRadiiCount"], 1, fb)

            fwn = payload["fullWidthNearMiss"]
            self.assertFalse(fwn["pass"], fwn)
            self.assertGreaterEqual(fwn["summary"]["leadingEdgeNearMissCount"], 1, fwn)
            self.assertEqual(fwn["leadingEdgeNearMisses"][0]["driftPx"], 4, fwn)

            mwo = payload["minWidthOverflow"]
            self.assertFalse(mwo["pass"], mwo)
            self.assertTrue(mwo["viewport"]["hasHorizontalOverflow"], mwo)
            self.assertGreaterEqual(len(mwo["overflowingElements"]), 1, mwo)
            top_overflow = mwo["overflowingElements"][0]
            self.assertEqual(top_overflow["selector"], 'div[data-testid="billing-matrix"]', mwo)
            self.assertIn("min-width: 640px", top_overflow["causes"], mwo)
            self.assertEqual(top_overflow["minWidth"], 640, mwo)
            self.assertEqual(len(mwo["overflowingElements"]), 1, mwo)
            self.assertIn("billing-matrix", mwo["overflowReason"], mwo)

            cascaded = payload["cascadedOverflow"]
            self.assertFalse(cascaded["pass"], cascaded)
            self.assertEqual(
                [item["selector"] for item in cascaded["overflowingElements"]],
                ["div.board"],
                cascaded,
            )
            self.assertTrue(cascaded["overflowReason"], cascaded)

            doc_only = payload["documentOverflow"]
            self.assertFalse(doc_only["pass"], doc_only)
            self.assertEqual(doc_only["overflowingElements"], [], doc_only)
            self.assertTrue(doc_only["viewport"]["hasHorizontalOverflow"], doc_only)
            self.assertEqual(doc_only["viewport"]["scrollWidth"], 400, doc_only)
            self.assertEqual(doc_only["viewport"]["width"], 390, doc_only)
            self.assertIn("overflowingElements is empty", doc_only["overflowReason"], doc_only)
            self.assertIn("400", doc_only["overflowReason"], doc_only)
            self.assertIn("390", doc_only["overflowReason"], doc_only)

            html_min = payload["htmlMinOverflow"]
            self.assertFalse(html_min["pass"], html_min)
            self.assertEqual(html_min["overflowingElements"][0]["selector"], "html", html_min)
            self.assertIn("min-width: 400px", html_min["overflowingElements"][0]["causes"], html_min)
            self.assertIn("html", html_min["overflowReason"], html_min)


class TriggerBoundaryTests(unittest.TestCase):
    # Reference routing benchmark prompts (both unambiguous and intentionally ambiguous)
    # used for offline description audits and live agent routing evaluations.
    ROUTING_BENCHMARKS: list[tuple[str, str | None]] = [
        ("精细打磨这个账单页面，把对齐和圆角修一下", "polish-my-product"),
        ("Polish this settings page and check DOM alignment", "polish-my-product"),
        ("不看源码跑一遍路人审计，看看陌生人会不会劝退", "johndoe-audit"),
        ("Run a 90-second black-box John Doe test on the live app", "johndoe-audit"),
        ("交棒给 Codex，把刚才踩过的坑写清楚", "another-guy"),
        ("Audit this half-finished PR written by another agent", "another-guy"),
        ("先跑 rebase 预检然后帮我开个 PR", "create-pull-request"),
        ("Triage the CodeRabbit review comments on my PR", "create-pull-request"),
        ("把当前脏工作区分批原子提交，盯 CI 合并后清理 worktree", "ship-it"),
        ("Ship it: slice atomic commits, watch CI, and merge", "ship-it"),
        # Ambiguous or out-of-scope prompts that should NOT silently collide
        ("审一下这个页面", None),
        ("review 这个 PR", None),
    ]

    def _load_descriptions(self) -> dict[str, str]:
        descriptions: dict[str, str] = {}
        for sdir in sorted(p for p in SKILLS_DIR.iterdir() if p.is_dir() and not p.name.startswith(".")):
            errs: list[str] = []
            fm = validate_repo_mod.parse_frontmatter(
                (sdir / "SKILL.md").read_text(encoding="utf-8"),
                f"skills/{sdir.name}/SKILL.md",
                errs,
            )
            self.assertEqual(errs, [], errs)
            descriptions[sdir.name] = str(fm.get("description", "")).strip()
        return descriptions

    def test_all_skills_declare_positive_and_negative_boundaries(self) -> None:
        descs = self._load_descriptions()
        self.assertEqual(
            set(descs.keys()),
            {"another-guy", "create-pull-request", "johndoe-audit", "polish-my-product", "ship-it"},
        )
        for name, desc in descs.items():
            self.assertLessEqual(len(desc), 1024, f"{name} description too long ({len(desc)})")
            self.assertIn("Use when", desc, f"{name} missing positive trigger guidance")
            self.assertIn("Do not use", desc, f"{name} missing negative 'Do not use' boundary")

        # Verify explicit disambiguation pairs called out in audit findings
        self.assertIn("johndoe-audit", descs["polish-my-product"])
        self.assertIn("polish-my-product", descs["johndoe-audit"])
        self.assertIn("ship-it", descs["create-pull-request"])
        self.assertIn("another-guy", descs["create-pull-request"])
        self.assertIn("general code review", descs["create-pull-request"].lower())
        self.assertIn("create-pull-request", descs["another-guy"])
        self.assertIn("routine code reviews", descs["another-guy"].lower())
        self.assertIn("create-pull-request", descs["ship-it"])

        # Verify benchmark target names match actual repository skills
        for prompt, expected in self.ROUTING_BENCHMARKS:
            self.assertTrue(prompt.strip())
            if expected is not None:
                self.assertIn(expected, descs)


if __name__ == "__main__":
    unittest.main()
