#!/usr/bin/env python3
"""Check mechanical PR text conventions, not readability or verification claims.

Usage:
  python pr_check.py --title-file /path/to/pr-title.txt --body-file /path/to/pr-body.md
  python pr_check.py --title-file ... --body-file ... --branch feat/my-feature

Exit 0 when mechanical checks pass (warnings do not fail), 1 on errors.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

TYPES = r"feat|fix|refactor|perf|test|docs|build|ci|chore|revert"
TITLE_RE = re.compile(rf"^({TYPES})(\([a-zA-Z0-9._/-]+\))?!?: [^\r\n]+$")
BRANCH_RE = re.compile(rf"^({TYPES})/[a-z0-9][a-z0-9._-]*$")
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


def main() -> int:
    _configure_stdio()
    parser = argparse.ArgumentParser(description="Mechanical check for PR title, branch, and body.")
    parser.add_argument("--title-file", required=True)
    parser.add_argument("--body-file", required=True)
    parser.add_argument("--branch", default="")
    args = parser.parse_args()

    errors: list[str] = []
    warnings: list[str] = []

    title = Path(args.title_file).read_text(encoding="utf-8").strip()
    body = Path(args.body_file).read_text(encoding="utf-8").strip()

    if not title:
        errors.append("PR title is empty.")
    elif not TITLE_RE.fullmatch(title):
        errors.append(
            "PR title must follow Conventional Commits: type(scope): summary; "
            "type must be one of feat/fix/refactor/perf/test/docs/build/ci/chore/revert."
        )
    else:
        if len(title) > 100:
            errors.append(f"PR title is too long ({len(title)} chars; max 100).")
        elif len(title) > 72:
            warnings.append(f"PR title exceeds 72 chars ({len(title)} chars); consider shortening.")

    if args.branch and not BRANCH_RE.fullmatch(args.branch):
        errors.append(
            "Branch name should match type/short-kebab-case "
            "(lowercase ASCII, digits, '.', '_', '-')."
        )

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
