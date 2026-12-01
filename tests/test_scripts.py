#!/usr/bin/env python3
"""Hermetic unit tests for helper scripts bundled in T4HD3R/skills."""

from __future__ import annotations

import importlib.util
import json
import os
import shutil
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
    def _run_check(self, title: str, body: str, branch: str = "") -> subprocess.CompletedProcess[str]:
        with tempfile.TemporaryDirectory() as td:
            t_file = Path(td) / "title.txt"
            b_file = Path(td) / "body.md"
            t_file.write_text(title, encoding="utf-8")
            b_file.write_text(body, encoding="utf-8")
            cmd = [sys.executable, "-B", str(PR_CHECK_PATH), "--title-file", str(t_file), "--body-file", str(b_file)]
            if branch:
                cmd.extend(["--branch", branch])
            return subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace")

    def test_valid_english_unicode_scopes_and_ticket_branches(self) -> None:
        r_en = self._run_check("feat(api/auth): add OAuth PKCE flow", "**TL;DR**: Adds PKCE.", "feat/oauth-pkce")
        self.assertEqual(r_en.returncode, 0, r_en.stdout + r_en.stderr)

        r_zh = self._run_check("feat(定价): 支持阶梯折扣计算", "**TL;DR**: 支持阶梯折扣。", "fix/ENG-142-login")
        self.assertEqual(r_zh.returncode, 0, r_zh.stdout + r_zh.stderr)

        r_nested = self._run_check("fix(ui): resolve narrow card overflow", "Summary text", "feat/PROJ-9/card-wrap")
        self.assertEqual(r_nested.returncode, 0, r_nested.stdout + r_nested.stderr)

    def test_rejects_placeholders_long_titles_and_bad_branches(self) -> None:
        r_todo = self._run_check("fix(core): handle edge case", "TODO: fill details later")
        self.assertNotEqual(r_todo.returncode, 0)

        r_long = self._run_check("feat(core): " + "a" * 95, "Valid body")
        self.assertNotEqual(r_long.returncode, 0)

        r_branch = self._run_check("fix(core): valid title", "Valid body", branch="Invalid_Branch")
        self.assertNotEqual(r_branch.returncode, 0)

        r_empty_scope = self._run_check("feat(   ): empty scope", "Valid body")
        self.assertNotEqual(r_empty_scope.returncode, 0)


class PrPublishTests(unittest.TestCase):
    def test_merge_pr_body_preserves_bot_blocks(self) -> None:
        existing = (
            "<!-- pr-agent-generated -->\n"
            "### **User description**\n"
            "Old summary\n"
            "___\n\n"
            "### **PR Type**\n"
            "Enhancement\n"
        )
        merged = pr_publish.merge_pr_body(existing, "New concise summary")
        self.assertIn("New concise summary", merged)
        self.assertIn("### **PR Type**", merged)
        self.assertNotIn("Old summary", merged)

        coderabbit = (
            "Old summary\n\n"
            "<!-- This is an auto-generated comment: summarize by coderabbit.ai -->\n"
            "Walkthrough\n"
        )
        merged_cr = pr_publish.merge_pr_body(coderabbit, "Fresh summary")
        self.assertIn("Fresh summary", merged_cr)
        self.assertIn("summarize by coderabbit.ai", merged_cr)
        self.assertNotIn("Old summary", merged_cr)

    def test_merge_pr_body_explicit_markers(self) -> None:
        existing = (
            "<!-- user-pr-body:start -->\nOld\n<!-- user-pr-body:end -->\n"
            "---\n### **Changes walkthrough**\nAuto content\n"
        )
        merged = pr_publish.merge_pr_body(existing, "Updated")
        self.assertIn("Updated", merged)
        self.assertIn("Auto content", merged)
        self.assertNotIn("Old", merged)

    def test_merge_pr_body_fail_closed_on_missing_boundary(self) -> None:
        broken = "<!-- pr-agent-generated -->\nNo user description heading here"
        with self.assertRaises(ValueError):
            pr_publish.merge_pr_body(broken, "Should not overwrite")

    def test_parse_remote_url_rejects_unconfigured_non_github_hosts(self) -> None:
        clean_env = {k: v for k, v in os.environ.items() if k not in ("GH_HOST", "GITEA_HOST", "GITEA_BASE_URL")}
        with mock.patch.dict(os.environ, clean_env, clear=True):
            self.assertEqual(pr_publish.parse_remote_url("git@github.com:org/repo.git")["platform"], "github")
            self.assertEqual(
                pr_publish.parse_remote_url("https://ghe.internal.example/org/repo.git", platform_override="github")[
                    "platform"
                ],
                "github",
            )
            # GitLab / Bitbucket / unconfigured hosts must NEVER default to Gitea
            with self.assertRaises(ValueError):
                pr_publish.parse_remote_url("git@gitlab.com:org/repo.git")
            with self.assertRaises(ValueError):
                pr_publish.parse_remote_url("https://bitbucket.org/org/repo.git")
            with self.assertRaises(ValueError):
                pr_publish.parse_remote_url("ssh://git@gitea.example.com:2222/org/repo.git")

        with mock.patch.dict(os.environ, {**clean_env, "GH_HOST": "ghe.corp.example"}, clear=True):
            self.assertEqual(pr_publish.parse_remote_url("git@ghe.corp.example:team/app.git")["platform"], "github")

        with mock.patch.dict(os.environ, {**clean_env, "GITEA_BASE_URL": "https://gitea.example.com"}, clear=True):
            self.assertEqual(
                pr_publish.parse_remote_url("ssh://git@gitea.example.com:2222/org/repo.git")["platform"], "gitea"
            )
            with self.assertRaises(ValueError):
                pr_publish.parse_remote_url("git@gitlab.com:org/repo.git")

    def test_gitea_refuses_http_and_mismatched_hosts(self) -> None:
        info_ssh = {"platform": "gitea", "host": "gitea.example.com", "owner": "org", "repo": "repo", "scheme": ""}
        info_http = {"platform": "gitea", "host": "gitea.example.com", "owner": "org", "repo": "repo", "scheme": "http"}
        clean_env = {k: v for k, v in os.environ.items() if k not in ("GITEA_BASE_URL", "GITEA_HOST")}

        with mock.patch.dict(os.environ, clean_env, clear=True):
            self.assertEqual(pr_publish.resolve_gitea_base_url(info_ssh), "https://gitea.example.com")
            with self.assertRaises(ValueError):
                pr_publish.resolve_gitea_base_url(info_http)
            with self.assertRaises(ValueError):
                pr_publish.resolve_gitea_base_url(info_ssh, override="http://gitea.example.com")
            with self.assertRaises(ValueError):
                pr_publish.resolve_gitea_base_url(info_ssh, override="https://other.example.com")
            with self.assertRaises(ValueError):
                pr_publish.gitea_request("http://gitea.example.com", "tok", "GET", "/version")


class AnotherGuySessionTests(unittest.TestCase):
    def test_secret_redaction_comprehensive(self) -> None:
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
        tg_tok = "123456789:" + "AAHgTuhKJcQlCqcAKDehjomHiJi6wFkBIZY"
        raw = "\n".join(
            [
                f"AWS={aws_key}",
                f"SLACK={slack_tok}",
                f"STRIPE={stripe_key}",
                f"GOOGLE={google_key}",
                f"JWT={jwt_tok}",
                "DB=postgres://admin:秘密Pass123@db.internal:5432/app",
                "DATABASE_PASSWORD=supersecretdbpass",
                f"OPENAI={openai_key}",
                f"GH={gh_tok}",
                f"TG={tg_tok}",
                "Authorization: Bearer abcdefghijklmnopqrstuvwx",
                "-----BEGIN PRIVATE KEY-----\nSECRETKEY\n-----END PRIVATE KEY-----",
                "bypass: normal_value",
            ]
        )
        clean = read_session.redact_secrets(raw)
        for leaked in (
            aws_key,
            slack_tok[:16],
            stripe_key[:16],
            google_key[:16],
            jwt_tok[:24],
            "秘密Pass123",
            "supersecretdbpass",
            openai_key[:16],
            gh_tok[:14],
            "AAHgTuh",
            "abcdefghijklmnopqrstuvwx",
            "SECRETKEY",
        ):
            self.assertNotIn(leaked, clean, f"Failed to redact {leaked} in:\n{clean}")
        self.assertIn("postgres://admin:[REDACTED]@db.internal:5432/app", clean)
        self.assertIn("bypass: normal_value", clean)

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
            finally:
                os.chdir(prev_cwd)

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

    def test_relay_path_git_and_non_git(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            non_git = Path(td) / "plain"
            non_git.mkdir()
            res_plain = read_session.resolve_relay_path(str(non_git))
            self.assertFalse(res_plain["is_git"])
            self.assertTrue(res_plain["latest"].endswith("latest.md"))

            git_dir = Path(td) / "repo"
            git_dir.mkdir()
            subprocess.run(["git", "-C", str(git_dir), "init"], check=True, capture_output=True)
            res_git = read_session.resolve_relay_path(str(git_dir))
            self.assertTrue(res_git["is_git"])
            self.assertIn("another-guy", res_git["latest"])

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
            for fn in ("plugin.json", "skills.sh.json", "README.md", "README.zh-CN.md", "CONTRIBUTING.md", "AGENTS.md", "LICENSE"):
                shutil.copy2(REPO_ROOT / fn, root / fn)

            self.assertEqual(validate_repo_mod.validate_repo(root), [])

            # Inject a leaked user home path and token literal
            readme = root / "README.md"
            sample_aws = "AKIA" + "IOSFODNN7EXAMPLE"
            readme.write_text(
                readme.read_text(encoding="utf-8") + f"\n/Users/realdeveloper/secret\n{sample_aws}\n",
                encoding="utf-8",
            )
            # Break Codex marketplace parity
            codex_plug = root / ".codex-plugin" / "plugin.json"
            data = json.loads(codex_plug.read_text(encoding="utf-8"))
            data["name"] = "mismatched-name"
            codex_plug.write_text(json.dumps(data), encoding="utf-8")

            errs = validate_repo_mod.validate_repo(root)
            joined = "\n".join(errs)
            self.assertIn("hardcoded OS user home path", joined)
            self.assertIn("unredacted AWS access key literal", joined)
            self.assertIn("Plugin name mismatch", joined)


class DomRulerSyntaxTests(unittest.TestCase):
    def test_node_syntax_if_available(self) -> None:
        node = shutil.which("node")
        if not node:
            self.skipTest("node not installed")
        proc = subprocess.run([node, "--check", str(DOM_RULER_PATH)], capture_output=True, text=True)
        self.assertEqual(proc.returncode, 0, proc.stdout + proc.stderr)


if __name__ == "__main__":
    unittest.main()
