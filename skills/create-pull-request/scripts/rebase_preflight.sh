#!/usr/bin/env bash
# Dry-run a rebase in an isolated worktree. The current branch is never modified.
# Usage: rebase_preflight.sh [repo] [remote] [base]
# Exit: 0 clean/up-to-date, 2 conflicts, 1 error or unknown failure.

set -euo pipefail

usage() {
  cat <<'EOF'
Usage: rebase_preflight.sh [repo] [remote] [base]

Dry-run a rebase in an isolated temporary worktree without modifying the current branch.

Arguments:
  repo    Path to Git repository (default: .)
  remote  Git remote name (default: origin)
  base    Base ref to rebase onto (default: auto-detected remote HEAD, main, or master)

Options:
  -h, --help  Show this help message and exit

Exit codes:
  0  Up-to-date or clean rebase
  2  Merge conflicts detected (current branch untouched)
  1  Error or invalid repository state
EOF
}

while [ $# -gt 0 ]; do
  case "$1" in
    -h|--help)
      usage
      exit 0
      ;;
    --)
      shift
      break
      ;;
    -*)
      echo "ERROR: Unknown option '$1'" >&2
      echo >&2
      usage >&2
      exit 1
      ;;
    *)
      break
      ;;
  esac
done

repo="${1:-.}"
remote="${2:-origin}"
base_arg="${3:-}"

if [ ! -d "$repo" ]; then
  echo "ERROR: Directory not found: $repo"
  exit 1
fi

cd -- "$repo"

if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  echo "ERROR: Not a Git repository: $repo"
  exit 1
fi

if ! git remote get-url "$remote" >/dev/null 2>&1; then
  echo "ERROR: Remote '$remote' not found"
  exit 1
fi

if ! git rev-parse --verify HEAD >/dev/null 2>&1; then
  echo "ERROR: Repository has no commits yet (unborn HEAD); create an initial commit first"
  exit 1
fi

branch=$(git rev-parse --abbrev-ref HEAD)
if [ "$branch" = "HEAD" ]; then
  echo "ERROR: Detached HEAD; check out a branch before running rebase preflight"
  exit 1
fi

case "$branch" in
  main|master|develop|dev|release/*)
    echo "ERROR: '$branch' is a shared branch; refusing to run rebase preflight on it"
    exit 1
    ;;
esac

if ! git fetch "$remote" --prune >/dev/null 2>&1; then
  echo "ERROR: git fetch '$remote' failed"
  exit 1
fi

base="$base_arg"
if [ -z "$base" ]; then
  base=$(git symbolic-ref --quiet --short "refs/remotes/$remote/HEAD" 2>/dev/null || true)
fi
if [ -z "$base" ]; then
  for candidate in "$remote/main" "$remote/master"; do
    if git show-ref --verify --quiet "refs/remotes/$candidate"; then
      base="$candidate"
      break
    fi
  done
fi
if [ -z "$base" ] || ! git rev-parse --verify "$base" >/dev/null 2>&1; then
  echo "ERROR: Could not determine base ref; pass it explicitly as the third argument"
  exit 1
fi

echo "Repo: $(git rev-parse --show-toplevel)"
echo "Branch: $branch"
echo "Base: $base"

if git merge-base --is-ancestor "$base" HEAD; then
  echo "Status: up-to-date (no rebase needed)"
  exit 0
fi

orig_head=$(git rev-parse HEAD)
behind=$(git rev-list --count "HEAD..$base")
ahead=$(git rev-list --count "$base..HEAD")

echo "Ahead: $ahead commit(s)"
echo "Behind: $behind commit(s)"
echo "Commits to replay:"
git log --reverse --date=short --format='- %ad %an: %s' "$base..HEAD"

tmpdir=$(mktemp -d "${TMPDIR:-/tmp}/pr-rebase-preflight.XXXXXX")
cleanup() {
  if [ -d "$tmpdir" ]; then
    git -C "$tmpdir" rebase --abort >/dev/null 2>&1 || true
    git worktree remove --force "$tmpdir" >/dev/null 2>&1 || true
    rm -rf "$tmpdir"
  fi
}
trap cleanup EXIT

if ! git worktree add --detach "$tmpdir" HEAD >/dev/null 2>&1; then
  echo "ERROR: Failed to create temporary worktree"
  exit 1
fi

set +e
git -C "$tmpdir" rebase "$base" >"$tmpdir/.rebase.log" 2>&1
rebase_status=$?
set -e

if [ "$rebase_status" -eq 0 ]; then
  echo "Status: clean rebase"
  exit 0
fi

conflicts=$(git -C "$tmpdir" -c core.quotePath=false diff --name-only --diff-filter=U 2>/dev/null || true)
if [ -n "$conflicts" ]; then
  echo "Status: conflicts detected"
  echo
  echo "Conflicting files:"
  while IFS= read -r path; do
    [ -z "$path" ] && continue
    code=$(git -C "$tmpdir" -c core.quotePath=false status --porcelain=v1 -- "$path" | awk 'NR==1 {print $1}')
    case "$code" in
      UU) label="both modified" ;;
      AA) label="both added" ;;
      DU) label="deleted by us, modified by base" ;;
      UD) label="modified by us, deleted by base" ;;
      AU) label="added by us" ;;
      UA) label="added by base" ;;
      DD) label="both deleted" ;;
      *)  label="unmerged" ;;
    esac

    echo
    echo "- $path"
    echo "  Conflict type: $code ($label)"

    ours=$(git -C "$tmpdir" log --date=short --format='%ad %an: %s' "$base..$orig_head" -- "$path" | head -5 || true)
    theirs=$(git -C "$tmpdir" log --date=short --format='%ad %an: %s' "$orig_head..$base" -- "$path" | head -5 || true)

    if [ -n "$ours" ]; then
      echo "  Our commits:"
      printf '%s\n' "$ours" | sed 's/^/    /'
    fi
    if [ -n "$theirs" ]; then
      echo "  Base commits:"
      printf '%s\n' "$theirs" | sed 's/^/    /'
    fi
    if [ -z "$ours" ] && [ -z "$theirs" ]; then
      echo "  Both sides touched this path, but no matching commit subjects were found."
    fi
  done <<< "$conflicts"

  echo
  echo "Current branch untouched. Report resolution options and wait for confirmation."
  exit 2
fi

echo "Status: preflight failed"
echo "Rebase failed without detectable merge conflicts. Log tail:"
tail -n 40 "$tmpdir/.rebase.log" 2>/dev/null || true
exit 1
