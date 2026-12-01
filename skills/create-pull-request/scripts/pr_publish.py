#!/usr/bin/env python3
"""Create or update a GitHub (including GHE) or Gitea Pull Request while preserving bot-generated sections fail-closed.

Usage:
  python3 -B pr_publish.py --base main --head feat/foo --title-file path/to/t.txt --body-file path/to/b.md
  python3 -B pr_publish.py --base main --head feat/foo --title-file path/to/t.txt --body-file path/to/b.md --dry-run
  python3 -B pr_publish.py --base main --head feat/foo --check

Environment:
  GH_HOST         Optional GitHub Enterprise hostname for auto-detection.
  GITEA_TOKEN     Required for Gitea repositories (sent strictly over HTTPS to a configured Gitea host).
  GITEA_BASE_URL  HTTPS origin URL for self-hosted Gitea (e.g. https://gitea.example.com).
  GITEA_HOST      Optional Gitea hostname allowlist for auto-detection (e.g. gitea.example.com).
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

USER_MARKER_START = "<!-- user-pr-body:start -->"
USER_MARKER_END = "<!-- user-pr-body:end -->"
PR_AGENT_MARKER = "<!-- pr-agent-generated -->"
USER_DESC_RE = re.compile(r"(?m)^###\s+\*\*User description\*\*\s*$")
# Matches common automated review bot footer blocks (Qodo PR-Agent, CodeRabbit, etc.).
BOT_TAIL_RE = re.compile(
    r"(?:\r?\n)+(?:(?:___+|---+)(?:\r?\n)+)?"
    r"(?:"
    r"###\s+\*\*PR Type\*\*|"
    r"###\s+\*\*Description\*\*|"
    r"###\s+\*\*Changes walkthrough\*\*|"
    r"###\s+Diagram Walkthrough|"
    r"<details>\s*<summary>\s*<h3>\s*File Walkthrough</h3>\s*</summary>|"
    r"<!--\s*(?:This is an auto-generated comment: summarize by coderabbit\.ai|walkthrough_start|summary by)\b"
    r")",
    re.IGNORECASE,
)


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


def validate_https_url(raw_url: str) -> str:
    """Require an HTTPS origin URL so API tokens are never sent over plaintext HTTP."""
    parsed = urllib.parse.urlparse(raw_url.strip())
    if parsed.scheme.lower() != "https" or not parsed.hostname:
        raise ValueError(
            f"Refusing non-HTTPS URL '{raw_url}'. HTTPS is strictly required before sending credentials."
        )
    return raw_url.strip().rstrip("/")


def merge_pr_body(existing_body: str, new_user_body: str) -> str:
    """Merge new user PR body into existing_body without overwriting bot-generated sections.

    Raises ValueError if bot markers are present but safe replacement boundaries cannot be
    located (fail-closed so automated summaries and walkthroughs are never clobbered).
    """
    existing = existing_body or ""
    cleaned_new = new_user_body.strip()

    if USER_MARKER_START in existing and USER_MARKER_END in existing:
        start_idx = existing.index(USER_MARKER_START) + len(USER_MARKER_START)
        end_idx = existing.index(USER_MARKER_END, start_idx)
        return existing[:start_idx] + "\n" + cleaned_new + "\n" + existing[end_idx:]

    has_pr_agent_marker = PR_AGENT_MARKER in existing
    user_desc_match = USER_DESC_RE.search(existing)
    tail_match = BOT_TAIL_RE.search(existing)

    if has_pr_agent_marker:
        if not user_desc_match or not tail_match or tail_match.start() < user_desc_match.end():
            raise ValueError(
                "Detected automated review bot marker, but failed to locate safe boundaries between "
                "user description and bot blocks; aborted overwrite to protect generated sections."
            )
        prefix = existing[: user_desc_match.end()]
        suffix = existing[tail_match.start() :]
        return f"{prefix}\n{cleaned_new}\n{suffix}"

    if tail_match:
        suffix = existing[tail_match.start() :]
        return f"{cleaned_new}\n{suffix}"

    return cleaned_new


def _has_bot_sections(body: str) -> bool:
    return PR_AGENT_MARKER in body or bool(BOT_TAIL_RE.search(body))


def parse_remote_url(
    remote_url: str,
    platform_override: str = "auto",
    base_url_override: str = "",
) -> dict[str, str]:
    """Parse SSH or HTTP(S) git remote URL into {platform, host, owner, repo, scheme}.

    Refuses to guess Gitea for arbitrary non-GitHub hosts (e.g. GitLab, Bitbucket) so
    GITEA_TOKEN is never sent to an unconfigured server.
    """
    url = remote_url.strip()
    scheme = ""
    host = ""
    path = ""

    if url.startswith(("http://", "https://", "ssh://")):
        parsed = urllib.parse.urlparse(url)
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
        host, path = m.group(1), m.group(2).lstrip("/")

    if path.endswith(".git"):
        path = path[:-4]
    parts = [p for p in path.split("/") if p]
    if len(parts) < 2:
        raise ValueError(f"Unable to extract owner/repo from remote URL: {remote_url}")
    owner, repo = parts[-2], parts[-1]

    bare_host = host.lower().split(":")[0]
    gh_host = _extract_hostname(os.environ.get("GH_HOST", ""))
    gitea_hosts = {
        h
        for h in (
            _extract_hostname(os.environ.get("GITEA_HOST", "")),
            _extract_hostname(os.environ.get("GITEA_BASE_URL", "")),
            _extract_hostname(base_url_override),
        )
        if h
    }

    if platform_override in ("github", "gitea"):
        platform = platform_override
    elif bare_host == "github.com" or bare_host.endswith(".github.com") or (gh_host and bare_host == gh_host):
        platform = "github"
    elif bare_host in gitea_hosts:
        platform = "gitea"
    else:
        raise ValueError(
            f"Unsupported or unconfigured git host '{bare_host}'. "
            "Pass --platform github (with GH_HOST for GitHub Enterprise) or --platform gitea "
            "(with HTTPS GITEA_BASE_URL or GITEA_HOST matching the remote host)."
        )

    return {
        "platform": platform,
        "host": host,
        "owner": owner,
        "repo": repo,
        "scheme": scheme,
    }


def resolve_gitea_base_url(info: dict[str, str], override: str = "") -> str:
    """Resolve a strictly HTTPS Gitea origin URL matching the configured remote host."""
    remote_host = _extract_hostname(info["host"])

    if override:
        base = validate_https_url(override)
    elif os.environ.get("GITEA_BASE_URL", "").strip():
        base = validate_https_url(os.environ["GITEA_BASE_URL"])
    elif info["scheme"] == "http":
        raise ValueError(
            f"Refusing insecure HTTP git remote '{info['host']}'. "
            "Configure an HTTPS remote or pass an HTTPS --base-url / GITEA_BASE_URL."
        )
    else:
        base = validate_https_url(f"https://{info['host']}")

    configured_host = _extract_hostname(base)
    if remote_host and configured_host != remote_host:
        raise ValueError(
            f"Gitea base URL host '{configured_host}' does not match git remote host '{remote_host}'. "
            "Refusing to send GITEA_TOKEN across mismatched hosts."
        )
    return base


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


def gitea_request(
    base_url: str,
    token: str,
    method: str,
    api_path: str,
    payload: dict[str, Any] | None = None,
) -> Any:
    safe_base = validate_https_url(base_url)
    url = f"{safe_base}/api/v1{api_path}"
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    headers = {
        "Authorization": f"token {token}",
        "Accept": "application/json",
    }
    if data is not None:
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as err:
        detail = err.read().decode("utf-8", errors="replace")[:500]
        raise RuntimeError(f"Gitea API {method} {api_path} failed (HTTP {err.code}): {detail}") from err


def find_gitea_pr(
    base_url: str, token: str, owner: str, repo: str, head: str, base: str
) -> dict[str, Any] | None:
    page = 1
    while page <= 5:
        prs = gitea_request(
            base_url,
            token,
            "GET",
            f"/repos/{owner}/{repo}/pulls?state=open&limit=50&page={page}",
        )
        if not prs:
            return None
        for pr in prs:
            pr_head = (pr.get("head") or {}).get("ref") or (pr.get("head") or {}).get("label")
            pr_base = (pr.get("base") or {}).get("ref")
            if pr_head == head and (not base or pr_base == base):
                return pr
        if len(prs) < 50:
            return None
        page += 1
    return None


def publish_gitea(
    info: dict[str, str],
    base: str,
    head: str,
    title: str,
    body: str,
    draft: bool,
    dry_run: bool,
    check_only: bool,
    base_url_override: str,
) -> dict[str, Any]:
    token = os.environ.get("GITEA_TOKEN", "").strip()
    if not token:
        raise RuntimeError("Missing environment variable GITEA_TOKEN. Export it in your shell before running.")
    base_url = resolve_gitea_base_url(info, base_url_override)
    owner, repo = info["owner"], info["repo"]
    existing = find_gitea_pr(base_url, token, owner, repo, head, base)

    if check_only:
        return {
            "platform": "gitea",
            "base_url": base_url,
            "repo": f"{owner}/{repo}",
            "existing_pr": (
                {"number": existing["number"], "url": existing["html_url"], "title": existing["title"]}
                if existing
                else None
            ),
        }

    final_title = f"WIP: {title}" if draft and not title.startswith(("WIP:", "Draft:")) else title

    if existing:
        merged_body = merge_pr_body(existing.get("body") or "", body)
        if dry_run:
            return {
                "platform": "gitea",
                "action": "update (dry-run)",
                "number": existing["number"],
                "url": existing["html_url"],
                "title": final_title,
                "preserved_bot_sections": _has_bot_sections(merged_body),
                "body_preview": merged_body[:800],
            }
        updated = gitea_request(
            base_url,
            token,
            "PATCH",
            f"/repos/{owner}/{repo}/pulls/{existing['number']}",
            {"title": final_title, "body": merged_body},
        )
        return {
            "platform": "gitea",
            "action": "updated",
            "number": updated["number"],
            "url": updated["html_url"],
            "title": updated["title"],
            "preserved_bot_sections": _has_bot_sections(merged_body),
        }

    if dry_run:
        return {
            "platform": "gitea",
            "action": "create (dry-run)",
            "base": base,
            "head": head,
            "title": final_title,
            "body_preview": body[:800],
        }

    created = gitea_request(
        base_url,
        token,
        "POST",
        f"/repos/{owner}/{repo}/pulls",
        {"base": base, "head": head, "title": final_title, "body": body.strip()},
    )
    return {
        "platform": "gitea",
        "action": "created",
        "number": created["number"],
        "url": created["html_url"],
        "title": created["title"],
    }


def run_gh(args: list[str], repo_dir: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["gh", *args],
        cwd=repo_dir,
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
) -> dict[str, Any]:
    auth = run_gh(["auth", "status"], repo_dir)
    if auth.returncode != 0:
        raise RuntimeError(f"gh is not authenticated or unavailable: {(auth.stderr or auth.stdout).strip()}")

    view = run_gh(["pr", "view", head, "--json", "number,url,state,title,body"], repo_dir)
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
            "repo": f"{info['owner']}/{info['repo']}",
            "existing_pr": (
                {"number": existing["number"], "url": existing["url"], "title": existing["title"]}
                if existing
                else None
            ),
        }

    if existing:
        merged_body = merge_pr_body(existing.get("body") or "", body)
        if dry_run:
            return {
                "platform": "github",
                "action": "update (dry-run)",
                "number": existing["number"],
                "url": existing["url"],
                "title": title,
                "preserved_bot_sections": _has_bot_sections(merged_body),
                "body_preview": merged_body[:800],
            }
        tmp_body = _write_temp_utf8(merged_body)
        try:
            edit = run_gh(
                ["pr", "edit", str(existing["number"]), "--title", title, "--body-file", str(tmp_body)],
                repo_dir,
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
            "preserved_bot_sections": _has_bot_sections(merged_body),
        }

    if dry_run:
        return {
            "platform": "github",
            "action": "create (dry-run)",
            "base": base,
            "head": head,
            "title": title,
            "draft": draft,
            "body_preview": body[:800],
        }

    tmp_body = _write_temp_utf8(body.strip())
    try:
        cmd = ["pr", "create", "--base", base, "--head", head, "--title", title, "--body-file", str(tmp_body)]
        if draft:
            cmd.append("--draft")
        create = run_gh(cmd, repo_dir)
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
    parser = argparse.ArgumentParser(description="Publish or update PR on GitHub (including GHE) or HTTPS Gitea.")
    parser.add_argument("--repo-dir", default=".")
    parser.add_argument("--remote", default="origin")
    parser.add_argument("--base", required=True)
    parser.add_argument("--head", required=True)
    parser.add_argument("--title-file", default="")
    parser.add_argument("--body-file", default="")
    parser.add_argument("--platform", choices=["auto", "github", "gitea"], default="auto")
    parser.add_argument("--draft", action="store_true")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--base-url", default="")
    args = parser.parse_args()

    try:
        remote_url = git_remote_url(args.repo_dir, args.remote)
        info = parse_remote_url(
            remote_url,
            platform_override=args.platform,
            base_url_override=args.base_url,
        )
        title = ""
        body = ""
        if not args.check:
            if not args.title_file or not args.body_file:
                raise ValueError("--title-file and --body-file are required unless --check is set.")
            title = Path(args.title_file).read_text(encoding="utf-8").strip()
            body = Path(args.body_file).read_text(encoding="utf-8").strip()
            if not title or not body:
                raise ValueError("PR title and body must both be non-empty.")

        if info["platform"] == "github":
            result = publish_github(
                args.repo_dir, info, args.base, args.head, title, body, args.draft, args.dry_run, args.check
            )
        else:
            result = publish_gitea(
                info, args.base, args.head, title, body, args.draft, args.dry_run, args.check, args.base_url
            )
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    except Exception as exc:
        print(f"ERROR: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
