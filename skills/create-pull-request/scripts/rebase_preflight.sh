#!/usr/bin/env bash
# Dry-run a rebase in an isolated worktree. The current branch is never modified.
# Usage: rebase_preflight.sh [repo] [remote] [base]
# Exit: 0 clean/up-to-date, 2 conflicts, 1 error or unknown failure.

set -euo pipefail

repo="${1:-.}"
remote="${2:-origin}"
base_arg="${3:-}"

cd "$repo"

if ! git rev-parse --is-inside-work-tree >/dev/null 2>&1; then
  echo "错误：不是 Git 仓库：$repo"
  exit 1
fi

if ! git remote get-url "$remote" >/dev/null 2>&1; then
  echo "错误：找不到远程 $remote"
  exit 1
fi

branch=$(git rev-parse --abbrev-ref HEAD)
if [ "$branch" = "HEAD" ]; then
  echo "错误：当前处于 detached HEAD，请先切到一个分支"
  exit 1
fi

case "$branch" in
  main|master|release/*)
    echo "错误：$branch 是共享分支，不在这个分支上做 rebase 预检"
    exit 1
    ;;
esac

if ! git fetch "$remote" --prune >/dev/null 2>&1; then
  echo "错误：git fetch $remote 失败"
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
  echo "错误：无法确定基准分支；请作为第三个参数传入"
  exit 1
fi

echo "仓库：$(git rev-parse --show-toplevel)"
echo "分支：$branch"
echo "基准：$base"

if git merge-base --is-ancestor "$base" HEAD; then
  echo "状态：已包含基准分支，无需 rebase"
  exit 0
fi

orig_head=$(git rev-parse HEAD)
behind=$(git rev-list --count "HEAD..$base")
ahead=$(git rev-list --count "$base..HEAD")

echo "领先：$ahead 个提交"
echo "落后：$behind 个提交"
echo "需要重放的提交："
git log --reverse --date=short --format='- %ad %an：%s' "$base..HEAD"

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
  echo "错误：无法创建临时 worktree"
  exit 1
fi

set +e
git -C "$tmpdir" rebase "$base" >"$tmpdir/.rebase.log" 2>&1
rebase_status=$?
set -e

if [ "$rebase_status" -eq 0 ]; then
  echo "状态：可以干净 rebase"
  exit 0
fi

conflicts=$(git -C "$tmpdir" diff --name-only --diff-filter=U 2>/dev/null || true)
if [ -n "$conflicts" ]; then
  echo "状态：有冲突"
  echo
  echo "冲突文件："
  while IFS= read -r path; do
    [ -z "$path" ] && continue
    code=$(git -C "$tmpdir" status --porcelain=v1 -- "$path" | awk 'NR==1 {print $1}')
    case "$code" in
      UU) label="双方都修改了" ;;
      AA) label="双方都新增了" ;;
      DU) label="我方删除、对方修改" ;;
      UD) label="我方修改、对方删除" ;;
      AU) label="我方新增" ;;
      UA) label="对方新增" ;;
      DD) label="双方都删除" ;;
      *)  label="未合并" ;;
    esac

    echo
    echo "- $path"
    echo "  冲突类型：$code（$label）"

    ours=$(git -C "$tmpdir" log --date=short --format='%ad %an：%s' "$base..$orig_head" -- "$path" | head -5 || true)
    theirs=$(git -C "$tmpdir" log --date=short --format='%ad %an：%s' "$orig_head..$base" -- "$path" | head -5 || true)

    if [ -n "$ours" ]; then
      echo "  我方提交："
      printf '%s\n' "$ours" | sed 's/^/    /'
    fi
    if [ -n "$theirs" ]; then
      echo "  基准分支提交："
      printf '%s\n' "$theirs" | sed 's/^/    /'
    fi
    if [ -z "$ours" ] && [ -z "$theirs" ]; then
      echo "  双方都改了这个路径，但没有找到对应的提交标题。"
    fi
  done <<< "$conflicts"

  echo
  echo "没有解决任何冲突。请汇报处理选项并等待用户。"
  exit 2
fi

echo "状态：预检失败"
echo "rebase 失败，但没有识别到冲突。日志："
tail -n 40 "$tmpdir/.rebase.log" 2>/dev/null || true
exit 1
