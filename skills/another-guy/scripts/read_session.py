#!/usr/bin/env python3
"""Harness-agnostic relay path resolver and cross-agent session digest extractor.

Supports portable `.git/another-guy/` relay packets for any harness, plus direct
session transcript extraction for Claude Code, OpenAI Codex CLI (`.jsonl` and
`.jsonl.zst` archives), and generic exported transcript files.

Uses a two-layer best-effort secret redaction pipeline:
  1. Built-in zero-dependency engine: structural RFC 3986 URI credential parser
     (`urllib.parse.urlsplit`), Gitleaks-aligned provider token prefixes,
     auth headers/cookies, quoted & unquoted secret assignments, and
     Shannon-entropy guards on sensitive keys.
  2. Optional `gitleaks` CLI second pass when `gitleaks` is installed on PATH.

Stdlib-only Python 3.9+, safe on Windows, macOS, and Linux.
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.parse
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator

try:
    from compression import zstd as _stdlib_zstd  # Python 3.14+ stdlib
except ImportError:
    _stdlib_zstd = None

APPLY_PATCH_FILE_RE = re.compile(
    r"^\*\*\*\s+(?:Update File|Add File|Delete File|Move to):\s*(.+?)\s*$",
    re.MULTILINE,
)

# Candidate URI matcher for structural credential redaction via urllib.parse.urlsplit.
URI_CANDIDATE_RE = re.compile(r"\b[A-Za-z][A-Za-z0-9+.-]{1,20}://[^\s'\"`<>()\[\]{}]+")
# Single-pass shell-word tokenizer for scoped `curl` credential redaction (prevents crossing into prose or `docker -u`).
_SHELL_TOK_RE = re.compile(r"&&|\|\||[|&;\r\n]|(?:[^\s|&;'\"]|'[^'\r\n]*'|\"[^\"\r\n]*\")+")
_CURL_BOOL_FLAGS = frozenset(
    {
        "-s",
        "-S",
        "-i",
        "-I",
        "-L",
        "-k",
        "-v",
        "-f",
        "-O",
        "-N",
        "-g",
        "-4",
        "-6",
        "-sS",
        "-sSL",
        "-fsSL",
        "-fsS",
        "--silent",
        "--show-error",
        "--fail",
        "--location",
        "--insecure",
        "--include",
        "--head",
        "--compressed",
        "--verbose",
    }
)
UUID_RE = re.compile(r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")

# Layer 1: high-confidence provider tokens, auth headers, private keys, and secret assignments.
SECRET_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (
        re.compile(r"-----BEGIN [A-Z0-9 ]*PRIVATE KEY-----[\s\S]*?-----END [A-Z0-9 ]*PRIVATE KEY-----"),
        "[REDACTED_PRIVATE_KEY]",
    ),
    # Cloud & SaaS provider tokens (aligned with Gitleaks high-confidence prefixes)
    (re.compile(r"\b(?:AKIA|ASIA|ABIA|ACCA)[0-9A-Z]{16}\b"), "[REDACTED_AWS_KEY]"),
    (re.compile(r"\bLTAI[A-Za-z0-9]{16,24}\b"), "[REDACTED_CLOUD_KEY]"),
    (re.compile(r"\b(?:xox[baprs]|xapp)-[0-9A-Za-z-]{10,}\b"), "[REDACTED_SLACK_TOKEN]"),
    (re.compile(r"\b(?:sk|rk|pk)_(?:live|test)_[0-9A-Za-z]{16,}\b"), "[REDACTED_STRIPE_KEY]"),
    (re.compile(r"\bwhsec_[0-9A-Za-z]{16,}\b"), "[REDACTED_WEBHOOK_SECRET]"),
    (re.compile(r"\bAIza[0-9A-Za-z_-]{35}\b"), "[REDACTED_GOOGLE_KEY]"),
    (re.compile(r"\b(?:gh[pousr]_[A-Za-z0-9_]{16,}|github_pat_[A-Za-z0-9_]{22,})\b"), "[REDACTED_GH_TOKEN]"),
    (re.compile(r"\b(?:glpat|gloas|gldt)-[A-Za-z0-9_-]{20,}\b"), "[REDACTED_TOKEN]"),
    (re.compile(r"\bhf_[A-Za-z0-9]{20,}\b"), "[REDACTED_HF_TOKEN]"),
    (re.compile(r"\b(?:npm_[A-Za-z0-9]{20,}|pypi-[A-Za-z0-9_-]{20,})\b"), "[REDACTED_TOKEN]"),
    (re.compile(r"\bSG\.[A-Za-z0-9_-]{16,}\.[A-Za-z0-9_-]{20,}\b"), "[REDACTED_TOKEN]"),
    (re.compile(r"\bdapi[0-9a-f]{32}(?:-\d)?\b"), "[REDACTED_TOKEN]"),
    (re.compile(r"\bdo[por]_v1_[0-9a-f]{64}\b"), "[REDACTED_TOKEN]"),
    (re.compile(r"\bsbp_[0-9a-f]{40}\b"), "[REDACTED_TOKEN]"),
    (re.compile(r"\blin_api_[A-Za-z0-9]{30,}\b"), "[REDACTED_TOKEN]"),
    (re.compile(r"\bpscale_(?:tkn|pw|oauth)_[A-Za-z0-9_=-]{20,}\b"), "[REDACTED_TOKEN]"),
    (re.compile(r"\bPMAK-[0-9a-f]{24}-[0-9a-f]{34}\b"), "[REDACTED_TOKEN]"),
    (re.compile(r"\bshpat_[0-9a-fA-F]{32}\b"), "[REDACTED_TOKEN]"),
    (re.compile(r"\bflyv1_[A-Za-z0-9+/=_-]{20,}\b"), "[REDACTED_TOKEN]"),
    (re.compile(r"\bAGE-SECRET-KEY-1[QPZRY9X8GF2TVDW0S3JN54KHCE6MUA7L]{58}\b"), "[REDACTED_PRIVATE_KEY]"),
    (re.compile(r"\bSK[0-9a-f]{32}\b"), "[REDACTED_KEY]"),
    (re.compile(r"\b(?:sk|rk|pk)-(?:ant-|proj-|svcacct-)?[A-Za-z0-9_-]{16,}\b"), "[REDACTED_KEY]"),
    (re.compile(r"\b\d{8,11}:AA[A-Za-z0-9_-]{28,}\b"), "[REDACTED_BOT_TOKEN]"),
    (re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b"), "[REDACTED_JWT]"),
    # Auth headers & cookies
    (
        re.compile(r"(?i)\b(Bearer|Basic|token)\s+(?!\[REDACTED\b)[A-Za-z0-9._~+/=-]{12,}"),
        r"\1 [REDACTED]",
    ),
    (
        re.compile(r"(?i)\b((?:Set-)?Cookie\s*:\s*)(?!\[REDACTED\b)([^\r\n;]{8,})"),
        r"\1[REDACTED]",
    ),
    (
        re.compile(r"(?i)\b((?:X-API-Key|X-Auth-Token|Private-Token|Api-Key)\s*:\s*)(?!\[REDACTED\b)([^\s\r\n'\";,]{8,})"),
        r"\1[REDACTED]",
    ),
    # Quoted secret assignments (supports passwords with spaces inside quotes)
    (
        re.compile(
            r"(?i)\b((?:[A-Z0-9_]*_)?(?:PASS|TOKEN)|"
            r"[A-Z0-9_]*(?:PASSWORD|PASSWD|SECRET|API_?KEY|ACCESS_KEY|"
            r"AUTH_?TOKEN|ACCESS_TOKEN|REFRESH_TOKEN|PRIVATE_KEY|CREDENTIAL))"
            r"([\"']?\s*[:=]\s*)"
            r"([\"'])(?!\[REDACTED\b)(?!(?:true|false|null|none)\3)"
            r"([^\"'\r\n]{4,})\3"
        ),
        r"\1\2\3[REDACTED]\3",
    ),
    # Unquoted secret assignments
    (
        re.compile(
            r"(?i)\b((?:[A-Z0-9_]*_)?(?:PASS|TOKEN)|"
            r"[A-Z0-9_]*(?:PASSWORD|PASSWD|SECRET|API_?KEY|ACCESS_KEY|"
            r"AUTH_?TOKEN|ACCESS_TOKEN|REFRESH_TOKEN|PRIVATE_KEY|CREDENTIAL))"
            r"([\"']?\s*[:=]\s*)"
            r"(?!\[REDACTED\b)(?!(?:true|false|null|none)\b)"
            r"([^\s'\",;}{]{4,})"
        ),
        r"\1\2[REDACTED]",
    ),
]

# Broader sensitive-context assignments protected by Shannon entropy check to catch unknown vendors.
SENSITIVE_ENTROPY_RE = re.compile(
    r"(?i)\b([A-Z0-9_-]*(?:KEY|SECRET|TOKEN|AUTH|CRED|SIGNING|WEBHOOK|DSN|PASSWD)[A-Z0-9_-]*)"
    r"([\"']?\s*[:=]\s*[\"']?)"
    r"(?!\[REDACTED\b)"
    r"([A-Za-z0-9._~+/=-]{20,})"
    r"([\"']?)"
)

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


def _shannon_entropy(value: str) -> float:
    if not value:
        return 0.0
    counts: dict[str, int] = {}
    for ch in value:
        counts[ch] = counts.get(ch, 0) + 1
    length = len(value)
    return -sum((c / length) * math.log2(c / length) for c in counts.values())


def _is_high_entropy_secret(value: str) -> bool:
    if len(value) < 20 or UUID_RE.fullmatch(value):
        return False
    # Skip obvious filesystem paths or URLs without credentials.
    if value.startswith(("/", "./", "../", "~/", "http://", "https://")) and "@" not in value:
        return False
    classes = sum(
        [
            any(c.islower() for c in value),
            any(c.isupper() for c in value),
            any(c.isdigit() for c in value),
            any(not c.isalnum() for c in value),
        ]
    )
    return classes >= 2 and _shannon_entropy(value) >= 3.8


def _redact_uri_passwords(text: str) -> str:
    """Structurally redact passwords from any RFC 3986 URI (including password-only URIs like redis://:pass@host)."""

    def _replace_uri(match: re.Match[str]) -> str:
        raw = match.group(0)
        trailing = ""
        while raw and raw[-1] in ".,;:!?":
            trailing = raw[-1] + trailing
            raw = raw[:-1]
        if "@" not in raw:
            return match.group(0)
        try:
            parsed = urllib.parse.urlsplit(raw)
        except ValueError:
            return match.group(0)
        netloc = parsed.netloc
        if "@" not in netloc:
            return match.group(0)
        userinfo, hostport = netloc.rsplit("@", 1)
        if ":" not in userinfo:
            return match.group(0)
        user, raw_pw = userinfo.split(":", 1)
        if not raw_pw or raw_pw.startswith("[REDACTED"):
            return match.group(0)
        redacted_netloc = f"{user}:[REDACTED]@{hostport}"
        rebuilt = urllib.parse.urlunsplit(
            (parsed.scheme, redacted_netloc, parsed.path, parsed.query, parsed.fragment)
        )
        return rebuilt + trailing

    return URI_CANDIDATE_RE.sub(_replace_uri, text)


def _redact_user_colon_pass(raw_val: str) -> str | None:
    trailing = ""
    val = raw_val
    while val and val[-1] in "`.,;)":
        trailing = val[-1] + trailing
        val = val[:-1]
    quote = ""
    inner = val
    if len(val) >= 2 and val[0] in ("'", '"') and val[-1] == val[0]:
        quote = val[0]
        inner = val[1:-1]
    if ":" not in inner:
        return None
    user, pw = inner.split(":", 1)
    if not pw or pw.startswith("[REDACTED"):
        return None
    return f"{quote}{user}:[REDACTED]{quote}{trailing}"


def _is_curl_cmd(tok: str) -> bool:
    cleaned = tok.strip("`\"'").lower()
    if not cleaned or "://" in cleaned:
        return False
    exe = cleaned.rsplit("/", 1)[-1].rsplit("\\", 1)[-1]
    return exe in {"curl", "curl.exe"}


def _redact_curl_credentials(text: str) -> str:
    """Redact passwords passed to `curl` via `-u`/`--user`/`-U`/`--proxy-user` without touching other CLIs."""
    if "curl" not in text.lower():
        return text

    tokens = list(_SHELL_TOK_RE.finditer(text))
    replacements: list[tuple[int, int, str]] = []
    in_curl = False
    expect_opt_arg = False
    i = 0
    while i < len(tokens):
        m = tokens[i]
        tok = m.group(0)

        if tok in {"&&", "||", "|", "&", ";", "\n", "\r"}:
            in_curl = False
            expect_opt_arg = False
            i += 1
            continue

        if not in_curl:
            if _is_curl_cmd(tok):
                in_curl = True
                expect_opt_arg = False
            i += 1
            continue

        # Inside a `curl` invocation.
        if expect_opt_arg and not tok.startswith("-"):
            expect_opt_arg = False
            i += 1
            continue
        expect_opt_arg = False

        if tok in {"-u", "--user", "-U", "--proxy-user"}:
            if i + 1 < len(tokens):
                nxt = tokens[i + 1]
                if nxt.group(0) not in {"&&", "||", "|", "&", ";", "\n", "\r"}:
                    redacted = _redact_user_colon_pass(nxt.group(0))
                    if redacted is not None:
                        replacements.append((nxt.start(), nxt.end(), redacted))
                    i += 2
                    continue
            i += 1
            continue

        for eq_prefix in ("--user=", "--proxy-user="):
            if tok.lower().startswith(eq_prefix):
                redacted = _redact_user_colon_pass(tok[len(eq_prefix) :])
                if redacted is not None:
                    replacements.append((m.start(), m.end(), tok[: len(eq_prefix)] + redacted))
                break
        else:
            if len(tok) > 2 and tok[:2] in {"-u", "-U"} and ":" in tok[2:]:
                redacted = _redact_user_colon_pass(tok[2:])
                if redacted is not None:
                    replacements.append((m.start(), m.end(), tok[:2] + redacted))
            elif tok.startswith("-"):
                if "=" not in tok and tok not in _CURL_BOOL_FLAGS:
                    expect_opt_arg = True
            elif tok == "\\" or any(ch in tok for ch in ("://", "/", ".", ":")) or tok.startswith(("$", "'", '"')):
                # Likely a URL, host:port, file path, shell var, or quoted argument of `curl`.
                pass
            else:
                # Bare prose/command word (e.g., `and docker run ...`) ends the `curl` span.
                in_curl = False
        i += 1

    if not replacements:
        return text
    parts: list[str] = []
    cursor = 0
    for start, end, repl in replacements:
        parts.append(text[cursor:start])
        parts.append(repl)
        cursor = end
    parts.append(text[cursor:])
    return "".join(parts)


def _redact_high_entropy_assignments(text: str) -> str:
    def _replace(match: re.Match[str]) -> str:
        val = match.group(3)
        if _is_high_entropy_secret(val):
            return f"{match.group(1)}{match.group(2)}[REDACTED_HIGH_ENTROPY]{match.group(4)}"
        return match.group(0)

    return SENSITIVE_ENTROPY_RE.sub(_replace, text)


def _redact_builtin(text: str) -> str:
    out = _redact_uri_passwords(text)
    out = _redact_curl_credentials(out)
    for pat, repl in SECRET_PATTERNS:
        out = pat.sub(repl, out)
    out = _redact_high_entropy_assignments(out)
    return out


def _redact_with_gitleaks(text: str) -> tuple[str, bool]:
    """Optional Layer 2: run local `gitleaks stdin` when installed to catch additional vendor patterns."""
    if not text or os.environ.get("ANOTHER_GUY_DISABLE_GITLEAKS") == "1":
        return text, False
    gitleaks_bin = shutil.which("gitleaks")
    if not gitleaks_bin:
        return text, False

    tmp_path: Path | None = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", suffix=".json", prefix="another-guy-gl-", delete=False
        ) as fh:
            tmp_path = Path(fh.name)
        proc = subprocess.run(
            [
                gitleaks_bin,
                "stdin",
                "--no-banner",
                "--exit-code",
                "0",
                "--report-format",
                "json",
                "--report-path",
                str(tmp_path),
            ],
            input=text,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=10,
        )
        if proc.returncode != 0 or not tmp_path.is_file():
            return text, False
        raw_report = tmp_path.read_text(encoding="utf-8", errors="replace").strip()
        if not raw_report:
            return text, True
        findings = json.loads(raw_report)
        if not isinstance(findings, list):
            return text, False
        secrets: list[str] = []
        for item in findings:
            if not isinstance(item, dict):
                continue
            cand = item.get("Secret") or item.get("Match")
            if isinstance(cand, str) and len(cand) >= 6 and not cand.startswith("[REDACTED"):
                secrets.append(cand)
        out = text
        for secret in sorted(set(secrets), key=len, reverse=True):
            out = out.replace(secret, "[REDACTED_GITLEAKS]")
        return out, True
    except Exception:
        return text, False
    finally:
        if tmp_path is not None:
            tmp_path.unlink(missing_ok=True)


def redact_secrets_with_meta(text: str, use_gitleaks: bool = True) -> tuple[str, str]:
    """Run layered best-effort redaction and report which engine(s) ran."""
    out = _redact_builtin(text)
    if use_gitleaks:
        out, used_gl = _redact_with_gitleaks(out)
        if used_gl:
            return out, "built-in + gitleaks"
    return out, "built-in"


def redact_secrets(text: str, use_gitleaks: bool = True) -> str:
    redacted, _ = redact_secrets_with_meta(text, use_gitleaks=use_gitleaks)
    return redacted


def _finalize_turns(turns: list[tuple[str, str]], max_turns: int, max_chars: int) -> tuple[list[tuple[str, str]], str]:
    clipped = [(role, _clip(body, max_chars, use_gitleaks=False)) for role, body in turns[-max_turns:]]
    if not clipped:
        _, used_gl = _redact_with_gitleaks("probe")
        return clipped, ("built-in + gitleaks" if used_gl else "built-in")
    # Run optional gitleaks once across the assembled turns rather than spawning a process per turn.
    sentinel = "\n<<<ANOTHER_GUY_TURN_SEP>>>\n"
    joined = sentinel.join(body for _, body in clipped)
    redacted_joined, used_gl = _redact_with_gitleaks(joined)
    if used_gl:
        parts = redacted_joined.split(sentinel)
        if len(parts) == len(clipped):
            clipped = [(role, part) for (role, _), part in zip(clipped, parts)]
            return clipped, "built-in + gitleaks"
    return clipped, "built-in"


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


def _resolve_git_scope_root(path_str: str) -> str:
    """Return normalized Git worktree root if path_str is inside a Git repo, else empty string."""
    if not path_str:
        return ""
    p = Path(path_str)
    if p.is_file():
        p = p.parent
    if not p.is_dir():
        return ""
    try:
        proc = subprocess.run(
            ["git", "-C", str(p), "rev-parse", "--show-toplevel"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=3,
        )
    except Exception:
        return ""
    if proc.returncode != 0 or not proc.stdout.strip():
        return ""
    return normalize_path_str(resolve_cwd_input(proc.stdout.strip()))


def _single_path_matches(cand_norm: str, target_norm: str, scope_root_norm: str) -> bool:
    if cand_norm == target_norm or cand_norm.startswith(target_norm + "/"):
        return True
    # Only match an ancestor session when it stays inside the same Git repo root
    # (prevents sessions started in `$HOME` or a parent projects folder from leaking into child repos).
    if scope_root_norm and target_norm.startswith(cand_norm + "/"):
        return cand_norm == scope_root_norm or cand_norm.startswith(scope_root_norm + "/")
    return False


def paths_match(candidate: str, target_norm: str, scope_root_norm: str = "") -> bool:
    if not target_norm:
        return True
    if not candidate:
        return False
    cand_raw = normalize_path_str(candidate)
    if _single_path_matches(cand_raw, target_norm, scope_root_norm):
        return True
    # Also resolve existing symlinked paths (e.g., /var vs /private/var on macOS).
    resolved = resolve_cwd_input(candidate)
    cand_resolved = normalize_path_str(resolved)
    return _single_path_matches(cand_resolved, target_norm, scope_root_norm)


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
                if (cwd and preview) or idx >= 200:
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
    return {"harness": "claude", "id": sid, "cwd": cwd, "preview": redact_secrets(preview, use_gitleaks=False), "path": str(path)}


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
                if (cwd and preview) or idx >= 200:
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
    return {"harness": "codex", "id": sid, "cwd": cwd, "preview": redact_secrets(preview, use_gitleaks=False), "path": str(path)}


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

    candidates.sort(key=lambda x: x[0], reverse=True)
    resolved_cwd = resolve_cwd_input(cwd_filter) if cwd_filter else ""
    target_norm = normalize_path_str(resolved_cwd) if resolved_cwd else ""
    scope_root_norm = _resolve_git_scope_root(resolved_cwd) if resolved_cwd else ""
    results: list[dict[str, Any]] = []
    # Scan deeper when filtering by workspace so multi-repo users still find recent repo sessions,
    # while bounding subprocess zstd probes when Python 3.14 stdlib zstd is unavailable.
    scan_cap = max(limit * 100, 1000) if target_norm else max(limit * 12, 80)
    zst_subproc_cap = 200
    zst_subproc_used = 0
    for mtime, kind, p in candidates[:scan_cap]:
        if p.name.lower().endswith(".zst") and _stdlib_zstd is None:
            if zst_subproc_used >= zst_subproc_cap:
                continue
            zst_subproc_used += 1
        meta = _parse_claude_meta(p) if kind == "claude" else _parse_codex_meta(p)
        meta["updated"] = datetime.fromtimestamp(mtime, tz=timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
        if target_norm and not paths_match(meta.get("cwd", ""), target_norm, scope_root_norm=scope_root_norm):
            continue
        results.append(meta)
        if len(results) >= limit:
            break
    return results


def _clip(text: str, max_chars: int, use_gitleaks: bool = True) -> str:
    clean = re.sub(r"\s+\n", "\n", text.strip())
    clean = redact_secrets(clean, use_gitleaks=use_gitleaks)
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

    final_turns, engine = _finalize_turns(turns, max_turns, max_chars)
    return {**meta, "turns": final_turns, "files": touched[:25], "redaction_engine": engine}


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

    final_turns, engine = _finalize_turns(turns, max_turns, max_chars)
    return {**meta, "turns": final_turns, "files": touched[:25], "redaction_engine": engine}


def extract_generic(path: Path, max_turns: int, max_chars: int) -> dict[str, Any]:
    lines = path.read_text(encoding="utf-8", errors="replace").splitlines()
    tail = "\n".join(lines[-max(max_turns * 4, 40) :])
    final_turns, engine = _finalize_turns([("EXCERPT", tail)], 1, max_chars * 3)
    return {
        "harness": "generic",
        "id": path.name,
        "cwd": str(path.parent),
        "path": str(path),
        "turns": final_turns,
        "files": [],
        "redaction_engine": engine,
    }


def detect_file_harness(path: Path) -> str:
    low = str(path).lower()
    if ".claude" in low:
        return "claude"
    if ".codex" in low:
        return "codex"
    if path.name.lower().endswith((".jsonl", ".jsonl.zst")):
        try:
            with _iter_jsonl_lines(path) as fh:
                first = next((ln for ln in fh if ln.strip()), "")
            if first:
                obj = json.loads(first)
                if obj.get("type") in ("session_meta", "response_item", "event_msg"):
                    return "codex"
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
    engine = data.get("redaction_engine", "built-in")
    lines = [
        f"# Cross-Harness Session Digest ({data.get('harness', 'unknown')})",
        f"- **Session ID**: `{data.get('id', '')}`",
        f"- **Workspace**: `{data.get('cwd', '')}`",
        f"- **Source**: `{data.get('path', '')}`",
        f"- **Redaction**: `{engine}` (best-effort; review before sharing externally)",
        "",
        "## Conversation Turns (Best-Effort Redacted)",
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
    p_list.add_argument("--harness", choices=["auto", "claude", "codex"], default="auto")
    p_list.add_argument("--cwd", default="")
    p_list.add_argument("--limit", type=int, default=10)
    p_list.add_argument("--json", action="store_true")

    p_ext = sub.add_parser("extract", help="Extract compact redacted digest from a session.")
    p_ext.add_argument("--harness", choices=["auto", "claude", "codex"], default="auto")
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
