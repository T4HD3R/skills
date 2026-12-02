#!/usr/bin/env python3
"""Check mechanical PR hygiene without forcing one team's style onto every repository.

Universal hard checks (always enforced):
  - Non-empty PR title (<= 100 chars; warns > 72 chars) and non-empty body
  - No leftover draft placeholders (TODO, TBD, [待填写], <fill in>)
  - Safe, non-shared branch name (blocks main/master/develop/release/* and invalid git ref syntax)

Title convention check (`--convention`):
  - `auto` (default): if `--repo-dir` is given and >= 60% of the last 10 commits (min 3) use
    Conventional Commits, warns when the PR title diverges; always flags malformed empty scopes like `feat( ): ...`.
  - `conventional`: strictly requires Conventional Commits (`type(scope): summary`).
  - `none`: skips Conventional Commit checks.

Usage:
  python3 -B pr_check.py --title-file /path/to/pr-title.txt --body-file /path/to/pr-body.md
  python3 -B pr_check.py --title-file ... --body-file ... --branch feature/login-rate-limit --repo-dir .
  python3 -B pr_check.py --title-file ... --body-file ... --convention conventional

Exit 0 when mechanical checks pass (warnings do not fail), 1 on errors.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path

TYPES = r"feat|fix|refactor|perf|style|test|docs|build|ci|chore|revert"
# Allow Unicode scopes (e.g. feat(价格): ...) as well as ASCII/path scopes.
CONVENTIONAL_TITLE_RE = re.compile(rf"^({TYPES})(?:\(([^\r\n()]+)\))?!?: [^\r\n]+$")
EMPTY_SCOPE_RE = re.compile(rf"^({TYPES})\(\s*\)!?:")
PROTECTED_BRANCHES = {"main", "master", "develop", "dev"}
# Reject git-check-ref-format invalid characters, whitespace, and path-traversal dots.
INVALID_BRANCH_CHARS_RE = re.compile(r"[\s~^:?*\[\]\\]|[\x00-\x1f\x7f]")
# Only flag standalone drafting markers; code and ordinary discussion may use TODO.
PLACEHOLDER_RE = re.compile(
    r"^\s*(?:[-*+]\s+)?(?:TODO|TBD)(?:\s*[:：].*)?\s*$|"
    r"\[(?:TODO|TBD|待填写|待补充)\]|"
    r"<(?:fill\s*in|todo|tbd)>",
    re.MULTILINE | re.IGNORECASE,
)


def _configure_stdio() -> None:
    for stream in (sys.stdout, sys.stderr):
        reconfigure = getattr(stream, "reconfigure", None)
        if callable(reconfigure):
            reconfigure(encoding="utf-8", errors="replace")


def _repo_uses_conventional_commits(repo_dir: str) -> bool:
    if not repo_dir:
        return False
    proc = subprocess.run(
        ["git", "-C", repo_dir, "log", "-n", "10", "--no-merges", "--format=%s"],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if proc.returncode != 0:
        return False
    subjects = [line.strip() for line in proc.stdout.splitlines() if line.strip()]
    if len(subjects) < 3:
        return False
    matches = sum(1 for subj in subjects if CONVENTIONAL_TITLE_RE.fullmatch(subj))
    return (matches / len(subjects)) >= 0.6


def _validate_branch(branch: str) -> str | None:
    if branch in PROTECTED_BRANCHES or branch.startswith("release/"):
        return f"Refusing shared/protected branch '{branch}'; open the PR from a topic branch."
    if (
        INVALID_BRANCH_CHARS_RE.search(branch)
        or ".." in branch
        or "@{" in branch
        or branch.startswith(("/", ".", "-"))
        or branch.endswith(("/", ".", ".lock"))
        or "//" in branch
    ):
        return f"Branch name '{branch}' is not a valid safe Git branch ref."
    return None


def main() -> int:
    _configure_stdio()
    parser = argparse.ArgumentParser(description="Mechanical check for PR title, branch safety, and body.")
    parser.add_argument("--title-file", required=True)
    parser.add_argument("--body-file", required=True)
    parser.add_argument("--branch", default="")
    parser.add_argument("--repo-dir", default="", help="Optional repo path for auto-detecting commit title conventions.")
    parser.add_argument(
        "--convention",
        choices=["auto", "conventional", "none"],
        default="auto",
        help="Title convention mode: auto (default), conventional (strict), or none.",
    )
    args = parser.parse_args()

    errors: list[str] = []
    warnings: list[str] = []

    title = Path(args.title_file).read_text(encoding="utf-8").strip()
    body = Path(args.body_file).read_text(encoding="utf-8").strip()

    if not title:
        errors.append("PR title is empty.")
    else:
        if "\n" in title or "\r" in title:
            errors.append("PR title must be a single line.")
        if len(title) > 100:
            errors.append(f"PR title is too long ({len(title)} chars; max 100).")
        elif len(title) > 72:
            warnings.append(f"PR title exceeds 72 chars ({len(title)} chars); consider shortening.")

        if args.convention != "none" and EMPTY_SCOPE_RE.match(title):
            errors.append("PR title has an empty Conventional Commit scope '()'; remove empty parentheses or add a scope.")
        elif args.convention == "conventional":
            match = CONVENTIONAL_TITLE_RE.fullmatch(title)
            if not match or (match.group(2) is not None and not match.group(2).strip()):
                errors.append(
                    "PR title must follow Conventional Commits: type(scope): summary; "
                    "type must be one of feat/fix/refactor/perf/style/test/docs/build/ci/chore/revert."
                )
        elif args.convention == "auto" and args.repo_dir and _repo_uses_conventional_commits(args.repo_dir):
            match = CONVENTIONAL_TITLE_RE.fullmatch(title)
            if not match or (match.group(2) is not None and not match.group(2).strip()):
                warnings.append(
                    "Repository history mostly uses Conventional Commits (type(scope): summary); "
                    "consider matching that style (or pass --convention conventional to enforce)."
                )

    if args.branch:
        branch_err = _validate_branch(args.branch.strip())
        if branch_err:
            errors.append(branch_err)

    if not body:
        errors.append("PR body is empty.")

    if PLACEHOLDER_RE.search(title) or PLACEHOLDER_RE.search(body):
        errors.append("Draft placeholder marker detected (TODO, TBD, [待填写], or <fill in>).")

    for warn in warnings:
        print(f"WARN: {warn}")
    for error in errors:
        print(f"ERROR: {error}")

    if errors:
        print(f"FAIL: {len(errors)} error(s)")
        return 1

    print("OK: mechanical checks passed; still verify accuracy and evidence against git diff.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
