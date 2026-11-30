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

    def test_valid_english_and_chinese_titles(self) -> None:
        r_en = self._run_check("feat(api/auth): add OAuth PKCE flow", "**TL;DR**: Adds PKCE.", "feat/oauth-pkce")
        self.assertEqual(r_en.returncode, 0, r_en.stdout + r_en.stderr)
        r_zh = self._run_check("fix(ui): 修复窄屏卡片溢出", "**一句话意图**：修复窄屏溢出。", "fix/mobile-overflow")
        self.assertEqual(r_zh.returncode, 0, r_zh.stdout + r_zh.stderr)

    def test_rejects_placeholders_long_titles_and_bad_branches(self) -> None:
        r_todo = self._run_check("fix(core): handle edge case", "TODO: fill details later")
        self.assertNotEqual(r_todo.returncode, 0)

        r_long = self._run_check("feat(core): " + "a" * 95, "Valid body")
        self.assertNotEqual(r_long.returncode, 0)

        r_branch = self._run_check("fix(core): valid title", "Valid body", branch="Invalid_Branch")
        self.assertNotEqual(r_branch.returncode, 0)


class PrPublishTests(unittest.TestCase):
    def test_merge_pr_body_preserves_pr_agent_blocks(self) -> None:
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

    def test_parse_remote_url_platforms(self) -> None:
        self.assertEqual(pr_publish.parse_remote_url("git@github.com:org/repo.git")["platform"], "github")
        self.assertEqual(
            pr_publish.parse_remote_url("https://ghe.internal.example/org/repo.git", platform_override="github")[
                "platform"
            ],
            "github",
        )
        self.assertEqual(
            pr_publish.parse_remote_url("ssh://git@gitea.example.com:2222/org/repo.git")["platform"], "gitea"
        )
        prev = os.environ.get("GH_HOST")
        try:
            os.environ["GH_HOST"] = "ghe.corp.example"
            self.assertEqual(pr_publish.parse_remote_url("git@ghe.corp.example:team/app.git")["platform"], "github")
        finally:
            if prev is None:
                os.environ.pop("GH_HOST", None)
            else:
                os.environ["GH_HOST"] = prev


class AnotherGuySessionTests(unittest.TestCase):
    def test_secret_redaction(self) -> None:
        raw = (
            "OPENAI=sk-proj-1234567890abcdefghij "
            "GH=ghp_1234567890abcdefghijklmn "
            "CF=cfut_1234567890abcdef "
            "TG=123456789:AAHgTuhKJcQlCqcAKDehjomHiJi6wFkBIZY "
            "Authorization: Bearer abcdefghijklmnopqrstuvwx "
            "-----BEGIN PRIVATE KEY-----\nSECRETKEY\n-----END PRIVATE KEY-----"
        )
        clean = read_session.redact_secrets(raw)
        for leaked in ("sk-proj-", "ghp_", "cfut_", "AAHgTuh", "abcdefghijklmnopqrstuvwx", "SECRETKEY"):
            self.assertNotIn(leaked, clean)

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

    def test_extract_codex_synthetic(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            p = Path(td) / "rollout.jsonl"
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
            self.assertEqual(res["turns"], [("USER", "Align sidebar icons"), ("ASSISTANT", "Unified 20px icon slots.")])

    def test_extract_antigravity_synthetic(self) -> None:
        with tempfile.TemporaryDirectory() as td:
            sdir = Path(td) / "agy-123" / ".system_generated" / "logs"
            sdir.mkdir(parents=True)
            p = sdir / "transcript.jsonl"
            lines = [
                json.dumps(
                    {
                        "type": "USER_INPUT",
                        "source": "USER_EXPLICIT",
                        "content": "<USER_REQUEST>\nRun black-box audit\n</USER_REQUEST>",
                    }
                ),
                json.dumps(
                    {
                        "type": "PLANNER_RESPONSE",
                        "content": "Found 2 trust issues on landing page.",
                        "tool_calls": [],
                    }
                ),
            ]
            p.write_text("\n".join(lines) + "\n", encoding="utf-8")
            res = read_session.extract_antigravity(p, max_turns=10, max_chars=500)
            self.assertEqual(res["id"], "agy-123")
            self.assertEqual(
                res["turns"],
                [("USER", "Run black-box audit"), ("ASSISTANT", "Found 2 trust issues on landing page.")],
            )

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
                                {"type": "input_text", "text": "Audit PR with key sk-proj-1234567890abcdefghij"},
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
            for fn in ("plugin.json", "skills.sh.json", "README.md", "README.zh-CN.md", "CONTRIBUTING.md", "AGENTS.md", "LICENSE"):
                shutil.copy2(REPO_ROOT / fn, root / fn)

            self.assertEqual(validate_repo_mod.validate_repo(root), [])

            # Inject a leaked user home path and token literal
            readme = root / "README.md"
            readme.write_text(
                readme.read_text(encoding="utf-8") + "\n/Users/realdeveloper/secret\nghp_1234567890abcdefghijklmnop\n",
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
            self.assertIn("unredacted GitHub token literal", joined)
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
