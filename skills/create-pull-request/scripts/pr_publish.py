#!/usr/bin/env python3
"""Create or update a GitHub (or GitHub Enterprise) Pull Request via `gh` CLI while protecting external/bot content fail-closed.

Wraps PR bodies created by this script in invisible `<!-- user-pr-body:start -->` /
`<!-- user-pr-body:end -->` markers. Updates only replace the content inside those markers so
manual edits or automated review bot sections (CodeRabbit, Copilot, Qodo PR-Agent, etc.)
outside the markers stay intact. When an existing PR has non-empty content without markers,
updates abort fail-closed unless `--force-replace` is passed explicitly.

Usage:
  python3 -B pr_publish.py --base main --head feat/foo --title-file path/to/t.txt --body-file path/to/b.md
  python3 -B pr_publish.py --base main --head feat/foo --title-file path/to/t.txt --body-file path/to/b.md --dry-run
  python3 -B pr_publish.py --base main --head feat/foo --title-file path/to/t.txt --body-file path/to/b.md --force-replace
  python3 -B pr_publish.py --base main --head feat/foo --check

Environment:
  GH_HOST  Optional GitHub Enterprise hostname (standard `gh` CLI environment variable).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.parse
from pathlib import Path
from typing import Any

USER_MARKER_START = "<!-- user-pr-body:start -->"
USER_MARKER_END = "<!-- user-pr-body:end -->"


def _configure_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            reconfigure(encoding="utf-8", errors="replace")


def _extract_hostname(raw: str) -> str:
    cleaned = raw.strip()
    if not cleaned:
        return ""
    if "://" in cleaned:
        parsed = urllib.parse.urlparse(cleaned)
        return (parsed.hostname or "").lower()
    return cleaned.lower().split(":")[0].strip("/")


def _extract_unwrapped_body(raw_body: str) -> str:
    """Return inner body text, unwrapping valid managed markers if already present."""
    cleaned = raw_body.strip()
    has_start = USER_MARKER_START in cleaned
    has_end = USER_MARKER_END in cleaned
    if not has_start and not has_end:
        return cleaned
    start_pos = cleaned.find(USER_MARKER_START)
    if start_pos == -1:
        raise ValueError("Malformed new PR body markers: found end marker without start marker.")
    start_idx = start_pos + len(USER_MARKER_START)
    end_idx = cleaned.find(USER_MARKER_END, start_idx)
    if end_idx == -1:
        raise ValueError("Malformed new PR body markers: missing or misordered end marker.")
    return cleaned[start_idx:end_idx].strip()


def wrap_user_body(user_body: str) -> str:
    """Wrap user PR body in invisible managed markers without nesting."""
    inner = _extract_unwrapped_body(user_body)
    return f"{USER_MARKER_START}\n{inner}\n{USER_MARKER_END}"


def _has_external_content(body: str) -> bool:
    """Return True when non-whitespace content exists outside the managed user-pr-body markers."""
    start_pos = body.find(USER_MARKER_START)
    if start_pos == -1:
        return False
    end_pos = body.find(USER_MARKER_END, start_pos + len(USER_MARKER_START))
    if end_pos == -1:
        return False
    before = body[:start_pos].strip()
    after = body[end_pos + len(USER_MARKER_END) :].strip()
    return bool(before or after)


def merge_pr_body(existing_body: str, new_user_body: str, *, force_replace: bool = False) -> str:
    """Merge new user PR body into existing_body without silently overwriting external content.

    - If `existing_body` has valid managed markers, replaces only the text between them.
    - If markers are malformed/incomplete, raises ValueError (fail-closed).
    - If `existing_body` has no markers and is empty or matches `new_user_body`, upgrades it
      to the wrapped managed format.
    - If `existing_body` has unmanaged non-empty content that differs from `new_user_body`,
      raises ValueError unless `force_replace=True`.
    """
    existing = existing_body or ""
    cleaned_new = _extract_unwrapped_body(new_user_body)

    if USER_MARKER_START in existing or USER_MARKER_END in existing:
        start_pos = existing.find(USER_MARKER_START)
        if start_pos == -1:
            raise ValueError("Malformed PR body markers: found end marker without start marker; aborted overwrite.")
        start_idx = start_pos + len(USER_MARKER_START)
        end_idx = existing.find(USER_MARKER_END, start_idx)
        if end_idx == -1:
            raise ValueError("Malformed PR body markers: missing or misordered end marker; aborted overwrite.")
        return existing[:start_idx] + "\n" + cleaned_new + "\n" + existing[end_idx:]

    existing_norm = existing.replace("\r\n", "\n").strip()
    new_norm = cleaned_new.replace("\r\n", "\n").strip()
    if not existing_norm or existing_norm == new_norm:
        return wrap_user_body(cleaned_new)

    if force_replace:
        return wrap_user_body(cleaned_new)

    preview = existing_norm[:300].replace("\n", " ")
    if len(existing_norm) > 300:
        preview += "..."
    raise ValueError(
        "Existing PR body has no managed user-pr-body markers and differs from the new body; "
        "refusing to silently overwrite potential manual edits or automated bot sections. "
        "Review the live PR body first, then either preserve external blocks manually or re-run "
        f"with --force-replace. Live body preview: {preview}"
    )


def _resolve_ssh_hostname(alias: str) -> str:
    """Resolve an SSH config Host alias (e.g. `github-work` -> `github.com`) via `ssh -G`."""
    if not alias or alias.startswith("-"):
        return alias
    ssh_bin = shutil.which("ssh")
    if not ssh_bin:
        return alias
    try:
        proc = subprocess.run(
            [ssh_bin, "-G", alias],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=2,
        )
    except Exception:
        return alias
    if proc.returncode != 0:
        return alias
    for line in proc.stdout.splitlines():
        if line.lower().startswith("hostname "):
            resolved = line.split(None, 1)[1].strip().lower()
            if resolved:
                return resolved
    return alias


def _is_supported_github_host(bare_host: str, gh_host: str) -> bool:
    return bare_host == "github.com" or bare_host.endswith(".github.com") or bool(gh_host and bare_host == gh_host)


def parse_remote_url(
    remote_url: str,
    hostname_override: str = "",
) -> dict[str, str]:
    """Parse SSH or HTTP(S) git remote URL and confirm it targets GitHub or a configured GHE host."""
    url = remote_url.strip()
    scheme = ""
    host = ""
    path = ""
    is_ssh = False

    if url.startswith(("http://", "https://", "ssh://")):
        parsed = urllib.parse.urlparse(url)
        is_ssh = parsed.scheme == "ssh"
        scheme = parsed.scheme if parsed.scheme in ("http", "https") else ""
        host = parsed.hostname or ""
        if parsed.port and parsed.scheme in ("http", "https"):
            host = f"{host}:{parsed.port}"
        path = parsed.path.lstrip("/")
    else:
        # SCP-like SSH: [user@]host:owner/repo(.git)
        m = re.match(r"^(?:[^@]+@)?([^:]+):(.+)$", url)
        if not m:
            raise ValueError(f"Unable to parse git remote URL: {remote_url}")
        is_ssh = True
        host, path = m.group(1), m.group(2).lstrip("/")

    if path.endswith(".git"):
        path = path[:-4]
    parts = [p for p in path.split("/") if p]
    if len(parts) < 2:
        raise ValueError(f"Unable to extract owner/repo from remote URL: {remote_url}")
    owner, repo = parts[-2], parts[-1]

    bare_host = host.lower().split(":")[0]
    gh_host = _extract_hostname(hostname_override) or _extract_hostname(os.environ.get("GH_HOST", ""))

    resolved_host = bare_host
    if not _is_supported_github_host(resolved_host, gh_host) and is_ssh:
        candidate = _resolve_ssh_hostname(bare_host)
        if _is_supported_github_host(candidate, gh_host):
            resolved_host = candidate

    if _is_supported_github_host(resolved_host, gh_host):
        return {
            "platform": "github",
            "host": resolved_host,
            "owner": owner,
            "repo": repo,
            "scheme": scheme,
        }

    raise ValueError(
        f"Unsupported or unconfigured git host '{bare_host}'. "
        "This publisher targets GitHub / GitHub Enterprise via `gh` CLI; "
        "for GitHub Enterprise, set GH_HOST or pass --hostname matching the remote host "
        "(SSH config Host aliases are resolved automatically via `ssh -G`)."
    )


def git_remote_url(repo_dir: str, remote: str = "origin") -> str:
    proc = subprocess.run(
        ["git", "-C", repo_dir, "remote", "get-url", remote],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=True,
    )
    return proc.stdout.strip()


def run_gh(args: list[str], repo_dir: str, host: str = "") -> subprocess.CompletedProcess[str]:
    env = os.environ.copy()
    if host and host != "github.com":
        env["GH_HOST"] = host
    return subprocess.run(
        ["gh", *args],
        cwd=repo_dir,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def _write_temp_utf8(content: str) -> Path:
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", suffix=".md", prefix="pr-body-", delete=False
    ) as fh:
        fh.write(content)
        return Path(fh.name)


def publish_github(
    repo_dir: str,
    info: dict[str, str],
    base: str,
    head: str,
    title: str,
    body: str,
    draft: bool,
    dry_run: bool,
    check_only: bool,
    force_replace: bool = False,
) -> dict[str, Any]:
    host = info.get("host", "")
    repo_ref = f"{info['owner']}/{info['repo']}"
    auth = run_gh(["auth", "status"], repo_dir, host=host)
    if auth.returncode != 0:
        raise RuntimeError(f"gh is not authenticated or unavailable: {(auth.stderr or auth.stdout).strip()}")

    view = run_gh(["pr", "view", head, "-R", repo_ref, "--json", "number,url,state,title,body"], repo_dir, host=host)
    existing: dict[str, Any] | None = None
    if view.returncode == 0 and view.stdout.strip():
        data = json.loads(view.stdout)
        if data.get("state") == "OPEN":
            existing = data
    elif view.returncode != 0 and "no pull requests found" not in (view.stderr or "").lower():
        raise RuntimeError(f"gh pr view failed: {(view.stderr or view.stdout).strip()}")

    if check_only:
        return {
            "platform": "github",
            "host": host,
            "repo": repo_ref,
            "existing_pr": (
                {"number": existing["number"], "url": existing["url"], "title": existing["title"]}
                if existing
                else None
            ),
        }

    if existing:
        merged_body = merge_pr_body(existing.get("body") or "", body, force_replace=force_replace)
        preserved_external = _has_external_content(merged_body)
        if dry_run:
            return {
                "platform": "github",
                "action": "update (dry-run)",
                "number": existing["number"],
                "url": existing["url"],
                "title": title,
                "preserved_external_content": preserved_external,
                "body_preview": merged_body[:800],
            }
        tmp_body = _write_temp_utf8(merged_body)
        try:
            edit = run_gh(
                ["pr", "edit", str(existing["number"]), "-R", repo_ref, "--title", title, "--body-file", str(tmp_body)],
                repo_dir,
                host=host,
            )
        finally:
            tmp_body.unlink(missing_ok=True)
        if edit.returncode != 0:
            raise RuntimeError(f"gh pr edit failed: {(edit.stderr or edit.stdout).strip()}")
        return {
            "platform": "github",
            "action": "updated",
            "number": existing["number"],
            "url": existing["url"],
            "title": title,
            "preserved_external_content": preserved_external,
        }

    wrapped_body = wrap_user_body(body)
    if dry_run:
        return {
            "platform": "github",
            "action": "create (dry-run)",
            "base": base,
            "head": head,
            "title": title,
            "draft": draft,
            "body_preview": wrapped_body[:800],
        }

    tmp_body = _write_temp_utf8(wrapped_body)
    try:
        cmd = ["pr", "create", "-R", repo_ref, "--base", base, "--head", head, "--title", title, "--body-file", str(tmp_body)]
        if draft:
            cmd.append("--draft")
        create = run_gh(cmd, repo_dir, host=host)
    finally:
        tmp_body.unlink(missing_ok=True)
    if create.returncode != 0:
        raise RuntimeError(f"gh pr create failed: {(create.stderr or create.stdout).strip()}")
    return {
        "platform": "github",
        "action": "created",
        "url": create.stdout.strip().splitlines()[-1],
        "title": title,
    }


def main() -> int:
    _configure_stdio()
    parser = argparse.ArgumentParser(description="Publish or update a GitHub / GitHub Enterprise PR via `gh` CLI.")
    parser.add_argument("--repo-dir", default=".")
    parser.add_argument("--remote", default="origin")
    parser.add_argument("--base", required=True)
    parser.add_argument("--head", required=True)
    parser.add_argument("--title-file", default="")
    parser.add_argument("--body-file", default="")
    parser.add_argument("--hostname", default="", help="Optional GitHub Enterprise hostname (defaults to GH_HOST).")
    parser.add_argument("--draft", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument(
        "--force-replace",
        action="store_true",
        help="Explicitly replace an existing unmanaged PR body that lacks user-pr-body markers.",
    )
    args = parser.parse_args()

    try:
        remote_url = git_remote_url(args.repo_dir, args.remote)
        info = parse_remote_url(remote_url, hostname_override=args.hostname)
        title = ""
        body = ""
        if not args.check:
            if not args.title_file or not args.body_file:
                raise ValueError("--title-file and --body-file are required unless --check is set.")
            title = Path(args.title_file).read_text(encoding="utf-8").strip()
            body = Path(args.body_file).read_text(encoding="utf-8").strip()
            if not title or not body:
                raise ValueError("PR title and body must both be non-empty.")

        result = publish_github(
            args.repo_dir,
            info,
            args.base,
            args.head,
            title,
            body,
            args.draft,
            args.dry_run,
            args.check,
            force_replace=args.force_replace,
        )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
