#!/usr/bin/env python3
"""Harness-agnostic relay path resolver and cross-agent session digest extractor.

Supports portable `.git/another-guy/` relay packets for any harness, plus direct
session transcript extraction for Claude Code, OpenAI Codex CLI (`.jsonl` and
`.jsonl.zst` archives), and generic exported transcript files.

Stdlib-only Python 3.9+, safe on Windows, macOS, and Linux.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import re
import shutil
import subprocess
import sys
import tempfile
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

try:
    from compression import zstd as _stdlib_zstd  # Python 3.14+ stdlib
except ImportError:
    _stdlib_zstd = None

USER_REQ_RE = re.compile(r"<USER_REQUEST>\s*(.*?)\s*</USER_REQUEST>", re.S)
APPLY_PATCH_FILE_RE = re.compile(
    r"^\*\*\*\s+(?:Update File|Add File|Delete File|Move to):\s*(.+?)\s*$",
    re.MULTILINE,
)

# Redact common tokens, API keys, JWTs, connection passwords, and private keys.
SECRET_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (
        re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z0-9 ]*PRIVATE KEY-----"),
        "[REDACTED_PRIVATE_KEY]",
    ),
    (
        re.compile(
            r"(\b(?:postgres(?:ql)?|mysql|mariadb|mongodb(?:\+srv)?|rediss?|amqps?|mssql|https?)://"
            r"[^:@/\s]+:)([^@\s]+)(@)",
            re.IGNORECASE,
        ),
        r"\1[REDACTED]\3",
    ),
    (re.compile(r"\b(?:AKIA|ASIA|ABIA|ACCA)[0-9A-Z]{16}\b"), "[REDACTED_AWS_KEY]"),
    (re.compile(r"\b(?:xox[baprs]|xapp)-[0-9A-Za-z-]{10,}\b"), "[REDACTED_SLACK_TOKEN]"),
    (re.compile(r"\b(?:sk|rk|pk)_(?:live|test)_[0-9A-Za-z]{16,}\b"), "[REDACTED_STRIPE_KEY]"),
    (re.compile(r"\bwhsec_[0-9A-Za-z]{16,}\b"), "[REDACTED_WEBHOOK_SECRET]"),
    (re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"), "[REDACTED_GOOGLE_KEY]"),
    (re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9_]{16,}|github_pat_[A-Za-z0-9_]{22,})\b"), "[REDACTED_GH_TOKEN]"),
    (re.compile(r"\b(?:glpat-[A-Za-z0-9_-]{20,}|npm_[A-Za-z0-9]{20,}|pypi-[A-Za-z0-9_-]{20,})\b"), "[REDACTED_TOKEN]"),
    (re.compile(r"\b(?:sk|rk|pk)-(?:ant-|proj-|svcacct-)?[A-Za-z0-9_-]{16,}\b"), "[REDACTED_KEY]"),
    (re.compile(r"\b\d{8,11}:AA[A-Za-z0-9_-]{28,}\b"), "[REDACTED_BOT_TOKEN]"),
    (re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b"), "[REDACTED_JWT]"),
    (
        re.compile(r"(?i)\b(Bearer|Basic|token)\s+(?!\[REDACTED\b)[A-Za-z0-9._~+/=-]{12,}"),
        r"\1 [REDACTED]",
    ),
    (
        re.compile(r"(?i)\b((?:Set-)?Cookie\s*:\s*)(?!\[REDACTED\b)([^\r\n;]{8,})"),
        r"\1[REDACTED]",
    ),
    (
        re.compile(
            r"(?i)\b((?:[A-Z0-9_]*_)?(?:PASS|TOKEN)|"
            r"[A-Z0-9_]*(?:PASSWORD|PASSWD|SECRET|API_?KEY|ACCESS_KEY|"
            r"AUTH_?TOKEN|ACCESS_TOKEN|REFRESH_TOKEN|PRIVATE_KEY|CREDENTIAL))"
            r"([\"']?\s*[:=]\s*[\"']?)"
            r"(?!\[REDACTED\b)(?!(?:true|false|null|none)\b)"
            r"([^\s'\",;}{]{4,})([\"']?)"
        ),
        r"\1\2[REDACTED]\4",
    ),
]

CODEX_BOILERPLATE_PREFIXES = (
    "# AGENTS.md instructions",
    "<INSTRUCTIONS>",
    "<environment_context>",
    "<permissions instructions>",
    "<collaboration_mode>",
    "<user_instructions>",
    "<turn_aborted>",
    "<skill>",
)


@contextmanager
def _iter_jsonl_lines(path: Path, raise_on_missing_zstd: bool = False) -> Iterator[Iterator[str]]:
    """Stream lines from plain .jsonl or .jsonl.zst without buffering huge archives."""
    if not path.name.lower().endswith(".zst"):
        with path.open("r", encoding="utf-8", errors="replace") as fh:
            yield fh
        return

    if _stdlib_zstd is not None:
        with _stdlib_zstd.open(path, "rt", encoding="utf-8", errors="replace") as fh:
            yield fh
        return

    zstd_bin = shutil.which("zstd")
    if not zstd_bin:
        if raise_on_missing_zstd:
            raise RuntimeError(
                f"Cannot read zstd archive '{path}': install 'zstd' CLI or use Python 3.14+."
            )
        yield iter(())
        return

    proc = subprocess.Popen(
        [zstd_bin, "-dcq", str(path)],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
    )
    assert proc.stdout is not None
    wrapper = io.TextIOWrapper(proc.stdout, encoding="utf-8", errors="replace")
    try:
        yield wrapper
    finally:
        try:
            wrapper.close()
        except Exception:
            pass
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait()
        else:
            proc.wait()


def _configure_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            reconfigure(encoding="utf-8", errors="replace")


def redact_secrets(text: str) -> str:
    out = text
    for pat, repl in SECRET_PATTERNS:
        out = pat.sub(repl, out)
    return out


def normalize_path_str(raw: str) -> str:
    """Normalize Windows, POSIX, and WSL paths for cross-environment cwd matching."""
    s = raw.strip().replace("\\", "/")
    wsl_match = re.match(r"^/mnt/([a-zA-Z])/(.*)$", s)
    if wsl_match:
        s = f"{wsl_match.group(1).lower()}:/{wsl_match.group(2)}"
    return s.rstrip("/").lower()


def resolve_cwd_input(raw: str) -> str:
    """Resolve relative paths like '.' or '../repo' and existing symlinks to an absolute path."""
    cleaned = raw.strip()
    if not cleaned:
        return ""
    is_win_drive = bool(re.match(r"^[a-zA-Z]:[\\/]", cleaned))
    if is_win_drive and sys.platform != "win32":
        return cleaned
    p = Path(cleaned).expanduser()
    if not p.is_absolute() or p.exists():
        try:
            return str(p.resolve())
        except OSError:
            return str(p.absolute())
    return cleaned


def paths_match(candidate: str, target_norm: str) -> bool:
    if not target_norm:
        return True
    if not candidate:
        return False
    cand_raw = normalize_path_str(candidate)
    if cand_raw == target_norm or cand_raw.startswith(target_norm + "/") or target_norm.startswith(cand_raw + "/"):
        return True
    # Also resolve existing symlinked paths (e.g., /var vs /private/var on macOS).
    resolved = resolve_cwd_input(candidate)
    cand_resolved = normalize_path_str(resolved)
    return (
        cand_resolved == target_norm
        or cand_resolved.startswith(target_norm + "/")
        or target_norm.startswith(cand_resolved + "/")
    )


def resolve_relay_path(repo_dir: str) -> dict[str, Any]:
    repo = Path(repo_dir).expanduser().resolve()
    proc = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "--git-common-dir"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode == 0 and proc.stdout.strip():
        raw_git = Path(proc.stdout.strip())
        common_dir = raw_git if raw_git.is_absolute() else (repo / raw_git).resolve()
        top_proc = subprocess.run(
            ["git", "-C", str(repo), "rev-parse", "--show-toplevel"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
        )
        repo_root = top_proc.stdout.strip() if top_proc.returncode == 0 else str(repo)
        relay_dir = common_dir / "another-guy"
        latest = relay_dir / "latest.md"
        return {
            "is_git": True,
            "repo_root": repo_root,
            "dir": str(relay_dir),
            "latest": str(latest),
            "exists": latest.exists(),
        }

    digest = hashlib.sha256(normalize_path_str(str(repo)).encode("utf-8")).hexdigest()[:10]
    slug = re.sub(r"[^a-zA-Z0-9._-]+", "-", repo.name or "workspace").strip("-") or "workspace"
    relay_dir = Path(tempfile.gettempdir()) / "another-guy" / f"{slug}-{digest}"
    latest = relay_dir / "latest.md"
    return {
        "is_git": False,
        "repo_root": None,
        "dir": str(relay_dir),
        "latest": str(latest),
        "exists": latest.exists(),
    }


def _extract_claude_text(content: Any) -> str:
    if isinstance(content, str):
        return content.strip()
    if isinstance(content, list):
        parts: list[str] = []
        for item in content:
            if isinstance(item, dict) and item.get("type") == "text":
                t = str(item.get("text", "")).strip()
                if t:
                    parts.append(t)
        return "\n".join(parts).strip()
    return ""


def _parse_claude_meta(path: Path) -> dict[str, Any]:
    cwd = ""
    sid = path.stem
    preview = ""
    try:
        with path.open("r", encoding="utf-8", errors="replace") as fh:
            for idx, line in enumerate(fh):
                if idx > 80 and cwd and preview:
                    break
                line = line.strip()
                if not line:
                    continue
                try:
                    obj = json.loads(line)
                except Exception:
                    continue
                if not cwd and obj.get("cwd"):
                    cwd = str(obj["cwd"])
                if obj.get("sessionId"):
                    sid = str(obj["sessionId"])
                if not preview and obj.get("type") == "user":
                    msg = obj.get("message") or {}
                    txt = _extract_claude_text(msg.get("content"))
                    if txt:
                        preview = re.sub(r"\s+", " ", txt)[:120]
    except Exception:
        pass
    return {"harness": "claude", "id": sid, "cwd": cwd, "preview": redact_secrets(preview), "path": str(path)}


def _codex_fallback_sid(path: Path) -> str:
    name = path.name
    if name.endswith(".jsonl.zst"):
        return name[: -len(".jsonl.zst")]
    if name.endswith(".zst"):
        return name[:-4]
    return path.stem


def _parse_codex_meta(path: Path) -> dict[str, Any]:
    cwd = ""
    sid = _codex_fallback_sid(path)
    preview = ""
    try:
        with _iter_jsonl_lines(path) as fh:
            for idx, line in enumerate(fh):
                if idx > 120 and cwd and preview:
                    break
                line = line.strip()
                if not line:
                    continue
                try:
                    obj = json.loads(line)
                except Exception:
                    continue
                tp = obj.get("type")
                pl = obj.get("payload") or {}
                if tp == "session_meta" and isinstance(pl, dict):
                    raw_id = pl.get("id") or pl.get("session_id")
                    if raw_id:
                        sid = str(raw_id)
                    if pl.get("cwd"):
                        cwd = str(pl["cwd"])
                elif tp == "event_msg" and isinstance(pl, dict) and pl.get("type") == "user_message" and not preview:
                    preview = re.sub(r"\s+", " ", str(pl.get("message", "")))[:120]
                elif (
                    tp == "response_item"
                    and isinstance(pl, dict)
                    and pl.get("type") == "message"
                    and pl.get("role") == "user"
                    and not preview
                ):
                    for item in pl.get("content") or []:
                        t = (
                            str(item.get("text", "")).strip()
                            if isinstance(item, dict)
                            else str(item).strip()
                            if isinstance(item, str)
                            else ""
                        )
                        if t and not t.startswith(CODEX_BOILERPLATE_PREFIXES):
                            preview = re.sub(r"\s+", " ", t)[:120]
                            break
    except Exception:
        pass
    return {"harness": "codex", "id": sid, "cwd": cwd, "preview": redact_secrets(preview), "path": str(path)}


def _parse_agy_meta(path: Path) -> dict[str, Any]:
    sid = path.parent.parent.parent.name
    cwd = ""
    preview = ""
    try:
        with path.open("r", encoding="utf-8", errors="replace") as fh:
            for idx, line in enumerate(fh):
                if idx > 80 and cwd and preview:
                    break
                line = line.strip()
                if not line:
                    continue
                try:
                    obj = json.loads(line)
                except Exception:
                    continue
                if not preview and obj.get("type") == "USER_INPUT" and obj.get("source") == "USER_EXPLICIT":
                    c = str(obj.get("content", ""))
                    m = USER_REQ_RE.search(c)
                    txt = (m.group(1) if m else c).strip()
                    preview = re.sub(r"\s+", " ", txt)[:120]
                if not cwd:
                    for tc in obj.get("tool_calls") or []:
                        args = tc.get("args") or {}
                        p = str(args.get("Path") or "")
                        if p and (":\\" in p or ":/" in p or p.startswith("/")):
                            if ".gemini" not in p.lower():
                                cwd = str(Path(p).parent)
                                break
    except Exception:
        pass
    return {"harness": "antigravity", "id": sid, "cwd": cwd, "preview": redact_secrets(preview), "path": str(path)}


def discover_sessions(harness: str = "auto", cwd_filter: str = "", limit: int = 10) -> list[dict[str, Any]]:
    home = Path.home()
    candidates: list[tuple[float, str, Path]] = []

    if harness in ("auto", "claude"):
        root = home / ".claude" / "projects"
        if root.exists():
            for p in root.rglob("*.jsonl"):
                if "subagents" in p.parts:
                    continue
                try:
                    candidates.append((p.stat().st_mtime, "claude", p))
                except OSError:
                    pass

    if harness in ("auto", "codex"):
        seen_codex: set[Path] = set()
        for sub_name in ("sessions", "archived_sessions"):
            root = home / ".codex" / sub_name
            if not root.exists():
                continue
            for pattern in ("*.jsonl", "*.jsonl.zst"):
                for p in root.rglob(pattern):
                    try:
                        resolved = p.resolve()
                        if resolved in seen_codex:
                            continue
                        seen_codex.add(resolved)
                        candidates.append((p.stat().st_mtime, "codex", p))
                    except OSError:
                        pass

    if harness in ("auto", "antigravity"):
        root = home / ".gemini" / "antigravity" / "brain"
        if root.exists():
            for d in root.iterdir():
                t = d / ".system_generated" / "logs" / "transcript.jsonl"
                if t.is_file():
                    try:
                        candidates.append((t.stat().st_mtime, "antigravity", t))
                    except OSError:
                        pass

    candidates.sort(key=lambda x: x[0], reverse=True)
    resolved_cwd = resolve_cwd_input(cwd_filter) if cwd_filter else ""
    target_norm = normalize_path_str(resolved_cwd) if resolved_cwd else ""
    results: list[dict[str, Any]] = []
    # Scan top recent candidates to avoid reading thousands of historical files.
    for mtime, kind, p in candidates[: max(limit * 12, 80)]:
        meta = (
            _parse_claude_meta(p)
            if kind == "claude"
            else _parse_codex_meta(p)
            if kind == "codex"
            else _parse_agy_meta(p)
        )
        meta["updated"] = datetime.fromtimestamp(mtime, tz=timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        if target_norm and not paths_match(meta.get("cwd", ""), target_norm):
            continue
        results.append(meta)
        if len(results) >= limit:
            break
    return results


def _clip(text: str, max_chars: int) -> str:
    clean = re.sub(r"\s+\n", "\n", text.strip())
    clean = redact_secrets(clean)
    if len(clean) <= max_chars:
        return clean
    return clean[: max_chars - 3].rstrip() + "..."


def _extract_patch_paths(patch_text: str) -> list[str]:
    if not patch_text:
        return []
    return [m.group(1).strip() for m in APPLY_PATCH_FILE_RE.finditer(patch_text) if m.group(1).strip()]


def extract_claude(path: Path, max_turns: int, max_chars: int) -> dict[str, Any]:
    meta = _parse_claude_meta(path)
    turns: list[tuple[str, str]] = []
    touched: list[str] = []
    seen_files: set[str] = set()

    with _iter_jsonl_lines(path, raise_on_missing_zstd=True) as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except Exception:
                continue
            tp = obj.get("type")
            msg = obj.get("message") or {}
            if tp == "user":
                txt = _extract_claude_text(msg.get("content"))
                if txt:
                    turns.append(("USER", txt))
            elif tp == "assistant":
                content = msg.get("content")
                if isinstance(content, list):
                    for item in content:
                        if isinstance(item, dict) and item.get("type") == "tool_use":
                            inp = item.get("input") or {}
                            fp = str(inp.get("file_path") or inp.get("path") or "").strip()
                            if fp and fp not in seen_files:
                                seen_files.add(fp)
                                touched.append(fp)
                txt = _extract_claude_text(content)
                if txt:
                    turns.append(("ASSISTANT", txt))

    return {**meta, "turns": [(r, _clip(t, max_chars)) for r, t in turns[-max_turns:]], "files": touched[:25]}


def extract_codex(path: Path, max_turns: int, max_chars: int) -> dict[str, Any]:
    meta = _parse_codex_meta(path)
    turns: list[tuple[str, str]] = []
    touched: list[str] = []
    seen_files: set[str] = set()

    def record_file(fp: str) -> None:
        cleaned = fp.strip()
        if cleaned and cleaned not in seen_files:
            seen_files.add(cleaned)
            touched.append(cleaned)

    def add_turn(role: str, text: str) -> None:
        t = text.strip()
        if not t:
            return
        if turns and turns[-1][0] == role and turns[-1][1] == t:
            return
        turns.append((role, t))

    with _iter_jsonl_lines(path, raise_on_missing_zstd=True) as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except Exception:
                continue
            tp = obj.get("type")
            pl = obj.get("payload") or {}
            if tp == "response_item" and pl.get("type") == "message":
                role = pl.get("role")
                parts: list[str] = []
                for item in pl.get("content") or []:
                    if isinstance(item, dict):
                        txt = str(item.get("text", "")).strip()
                        if not txt:
                            continue
                        if role == "user" and txt.startswith(CODEX_BOILERPLATE_PREFIXES):
                            continue
                        parts.append(txt)
                    elif isinstance(item, str) and item.strip():
                        parts.append(item.strip())
                joined = "\n".join(parts).strip()
                if role == "user":
                    add_turn("USER", joined)
                elif role == "assistant":
                    add_turn("ASSISTANT", joined)
            elif tp == "event_msg":
                et = pl.get("type")
                if et == "user_message":
                    add_turn("USER", str(pl.get("message", "")))
                elif et == "agent_message":
                    add_turn("ASSISTANT", str(pl.get("message", "")))
            elif tp == "response_item" and pl.get("type") in ("function_call", "custom_tool_call"):
                raw_args = str(pl.get("arguments") or pl.get("input") or "")
                try:
                    parsed = json.loads(raw_args) if raw_args.startswith("{") else {}
                except Exception:
                    parsed = {}
                if isinstance(parsed, dict):
                    fp = str(parsed.get("path") or parsed.get("file_path") or "").strip()
                    if fp:
                        record_file(fp)
                    for key in ("patch", "input", "content"):
                        val = parsed.get(key)
                        if isinstance(val, str):
                            for patched in _extract_patch_paths(val):
                                record_file(patched)
                for patched in _extract_patch_paths(raw_args):
                    record_file(patched)

    return {**meta, "turns": [(r, _clip(t, max_chars)) for r, t in turns[-max_turns:]], "files": touched[:25]}


def extract_antigravity(path: Path, max_turns: int, max_chars: int) -> dict[str, Any]:
    meta = _parse_agy_meta(path)
    turns: list[tuple[str, str]] = []
    touched: list[str] = []
    seen_files: set[str] = set()
    all_assistant_fallback: list[str] = []

    with _iter_jsonl_lines(path, raise_on_missing_zstd=True) as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except Exception:
                continue
            tp = obj.get("type")
            if tp == "USER_INPUT" and obj.get("source") == "USER_EXPLICIT":
                raw = str(obj.get("content", ""))
                m = USER_REQ_RE.search(raw)
                txt = (m.group(1) if m else raw).strip()
                if txt and not txt.startswith(("[plan review]", "BROWSER_HOST_FACTS")):
                    turns.append(("USER", txt))
            elif tp == "PLANNER_RESPONSE":
                tcs = obj.get("tool_calls") or []
                for tc in tcs:
                    args = tc.get("args") or {}
                    fp = str(args.get("Path") or "").strip()
                    if fp and fp not in seen_files and ".gemini" not in fp.lower():
                        seen_files.add(fp)
                        touched.append(fp)
                txt = str(obj.get("content") or "").strip()
                if txt:
                    all_assistant_fallback.append(txt)
                    if not tcs:
                        turns.append(("ASSISTANT", txt))

    if not any(r == "ASSISTANT" for r, _ in turns) and all_assistant_fallback:
        turns.append(("ASSISTANT", all_assistant_fallback[-1]))

    return {**meta, "turns": [(r, _clip(t, max_chars)) for r, t in turns[-max_turns:]], "files": touched[:25]}


def extract_generic(path: Path, max_turns: int, max_chars: int) -> dict[str, Any]:
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    tail = "\n".join(lines[-max(max_turns * 4, 40) :])
    return {
        "harness": "generic",
        "id": path.name,
        "cwd": str(path.parent),
        "path": str(path),
        "turns": [("EXCERPT", _clip(tail, max_chars * 3))],
        "files": [],
    }


def detect_file_harness(path: Path) -> str:
    low = str(path).lower()
    if ".claude" in low:
        return "claude"
    if ".codex" in low:
        return "codex"
    if "antigravity" in low and path.name == "transcript.jsonl":
        return "antigravity"
    if path.name.lower().endswith((".jsonl", ".jsonl.zst")):
        try:
            with _iter_jsonl_lines(path) as fh:
                first = next((ln for ln in fh if ln.strip()), "")
            if first:
                obj = json.loads(first)
                if obj.get("type") in ("session_meta", "response_item", "event_msg"):
                    return "codex"
                if obj.get("type") in ("USER_INPUT", "PLANNER_RESPONSE"):
                    return "antigravity"
                if "sessionId" in obj or obj.get("type") in ("mode", "last-prompt", "permission-mode", "user", "assistant"):
                    return "claude"
        except Exception:
            pass
    return "generic"


def resolve_target_session(harness: str, session_arg: str, cwd_filter: str) -> tuple[str, Path]:
    if session_arg:
        direct = Path(session_arg).expanduser()
        if direct.is_file():
            detected = detect_file_harness(direct) if harness == "auto" else harness
            return detected, direct
        all_sessions = discover_sessions(harness=harness, cwd_filter="", limit=200)
        for s in all_sessions:
            if s["id"] == session_arg or s["id"].startswith(session_arg):
                return s["harness"], Path(s["path"])
        raise FileNotFoundError(f"No session matching '{session_arg}' found.")

    matches = discover_sessions(harness=harness, cwd_filter=cwd_filter, limit=1)
    if not matches:
        if cwd_filter:
            resolved = resolve_cwd_input(cwd_filter)
            raise FileNotFoundError(
                f"No sessions found for workspace '{resolved}' (harness={harness}). "
                "Omit --cwd or pass --session <id-or-path> to inspect another workspace."
            )
        raise FileNotFoundError(f"No sessions found for harness={harness}.")
    return matches[0]["harness"], Path(matches[0]["path"])


def format_digest(data: dict[str, Any]) -> str:
    lines = [
        f"# Cross-Harness Session Digest ({data.get('harness', 'unknown')})",
        f"- **Session ID**: `{data.get('id', '')}`",
        f"- **Workspace**: `{data.get('cwd', '')}`",
        f"- **Source**: `{data.get('path', '')}`",
        "",
        "## Conversation Turns (Secret-Redacted)",
    ]
    for role, text in data.get("turns") or []:
        lines.append(f"### {role}")
        lines.append(text)
        lines.append("")
    files = data.get("files") or []
    if files:
        lines.append("## Touched Files Observed")
        for fp in files:
            lines.append(f"- `{fp}`")
    return "\n".join(lines).rstrip() + "\n"


def main() -> int:
    _configure_stdio()
    parser = argparse.ArgumentParser(description="Another-Guy cross-harness relay & session reader.")
    sub = parser.add_subparsers(dest="cmd", required=True)

    p_rel = sub.add_parser("relay-path", help="Resolve zero-pollution relay path for a workspace.")
    p_rel.add_argument("--repo", default=".")

    p_list = sub.add_parser("list", help="List recent sessions across harnesses.")
    p_list.add_argument("--harness", choices=["auto", "claude", "codex", "antigravity"], default="auto")
    p_list.add_argument("--cwd", default="")
    p_list.add_argument("--limit", type=int, default=10)
    p_list.add_argument("--json", action="store_true")

    p_ext = sub.add_parser("extract", help="Extract compact redacted digest from a session.")
    p_ext.add_argument("--harness", choices=["auto", "claude", "codex", "antigravity"], default="auto")
    p_ext.add_argument("--session", default="")
    p_ext.add_argument("--cwd", default="")
    p_ext.add_argument("--latest", action="store_true")
    p_ext.add_argument("--max-turns", type=int, default=20)
    p_ext.add_argument("--max-chars", type=int, default=600)
    p_ext.add_argument("--json", action="store_true")

    args = parser.parse_args()

    try:
        if args.cmd == "relay-path":
            print(json.dumps(resolve_relay_path(args.repo), ensure_ascii=False, indent=2))
            return 0

        if args.cmd == "list":
            items = discover_sessions(harness=args.harness, cwd_filter=args.cwd, limit=args.limit)
            if args.json:
                print(json.dumps(items, ensure_ascii=False, indent=2))
            elif not items:
                print("No matching sessions found.")
            else:
                for it in items:
                    print(
                        f"[{it['harness']:11s}] {it['updated']} | {it['id'][:12]} | "
                        f"cwd={it['cwd']} | {it['preview']}"
                    )
            return 0

        if args.cmd == "extract":
            if not args.session and not args.latest:
                args.latest = True
            kind, path = resolve_target_session(args.harness, args.session, args.cwd)
            if kind == "claude":
                data = extract_claude(path, args.max_turns, args.max_chars)
            elif kind == "codex":
                data = extract_codex(path, args.max_turns, args.max_chars)
            elif kind == "antigravity":
                data = extract_antigravity(path, args.max_turns, args.max_chars)
            else:
                data = extract_generic(path, args.max_turns, args.max_chars)

            if args.json:
                print(json.dumps(data, ensure_ascii=False, indent=2))
            else:
                print(format_digest(data))
            return 0
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1

    return 1


if __name__ == "__main__":
    raise SystemExit(main())
