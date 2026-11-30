---
name: ship-it
description: >-
  Orchestrate end-to-end engineering delivery: feature branch & multi-worktree
  ownership guard, local quality gates, logical atomic Conventional Commits,
  pre-PR diff self-review, PR creation (delegating to create-pull-request),
  CI watch-and-fix loop, merge, main sync, and post-merge branch/worktree
  cleanup. Use when asked to ship, wrap up, commit in batches, open a PR +
  wait for CI + merge, clean stale worktrees, or deliver changes ("收尾",
  "分批次提交", "开PR跑CI合并", "提交并上线", "清理分支和worktree",
  "ship it").
license: MIT
compatibility: >-
  Requires git and your project's local toolchain; GitHub PR/CI automation uses gh CLI.
metadata:
  author: T4HD3R
  version: "1.1.0"
---

# Ship It

Take completed work across the finish line cleanly: scoped branch, green local gates, atomic history, honest PR, green CI, clean merge, and optional verified release.

## Non-Negotiable Rules

1. **Never commit directly on shared branches**: If on `main`, `master`, or `release/*`, create a scoped branch (`feat/`, `fix/`, `perf/`, `refactor/`, `docs/`, `chore/`) before staging commits.
2. **Never bypass hooks**: Run formatters, linters, typechecks, and git hooks (`lefthook`, `husky`, `pre-commit`) without `--no-verify`.
3. **Never dump unrelated edits into one commit**: Stage explicit file paths (`git add <path>`) grouped by logical concern; never run blind `git add -A` or `git add .` when changes span multiple concerns.
4. **Respect authorization boundaries**: Stop after local commits if the user only asked to commit locally. Push, open/update PRs, merge, or deploy only when explicitly requested.
5. **Never merge red CI or invent test passes**: Watch real CI results; report exact commands and outcomes honestly.

---

## Delivery Pipeline

### Step 1 — Branch & Repository Contract Check
1. Inspect `git status -sb`, `git branch -vv`, `git worktree list`, and `git remote -v`.
2. **Multi-Worktree & Untracked File Ownership Guard**:
   - Explicitly separate changes created by the current task from pre-existing untracked files or edits belonging to parallel worktrees/collaborators.
   - Never stage, commit, stash-drop, or delete foreign files without explicit confirmation; list them separately if uncertain.
3. Detect project rules and conventions:
   - Read `AGENTS.md` / `CLAUDE.md` / `CONTRIBUTING.md` if present.
   - Inspect `git log -n 10 --oneline` to match the repo's commit & PR language (English vs Chinese) and Conventional Commits style.
   - Identify package manager (`pnpm`, `npm`, `bun`, `uv`, `cargo`, `go`), CI workflows (`.github/workflows/`), git hooks, and release tooling (e.g., `changesets`).
4. If currently on a shared branch (`main`/`master`/`release/*`), create and check out a scoped `type/short-kebab-case` branch before committing.

### Step 2 — Local Quality Gates
Run the affected repository gates (preferring the project's declared scripts):
- Formatting check (e.g., `fmt:check`, `oxfmt`, `prettier`, `gofmt`)
- Linting (e.g., `lint`, `oxlint`, `eslint`, `golangci-lint`)
- Type checking (`typecheck`, `tsc --noEmit`)
- Tests (`test`, `vitest`, `pytest`, `go test`)
- Production build & project doctors (e.g., `build`, `knip`, framework/UI checks)

Fix any real errors cleanly before staging commits. Do not silence errors or skip failing checks.

### Step 3 — Logical Atomic Commit Slicing
1. Inspect `git status --porcelain` and `git diff --stat`.
2. Partition modified and new files into clean, self-contained commits ordered logically (e.g., `schema/domain -> backend/api -> ui -> tests/docs`).
3. Stage explicit paths per batch (`git add <file1> <file2>`) and commit with concise Conventional Commits (`type(scope): summary`) matching the repo's language.
4. Confirm `git status --porcelain` is clean when all slices are committed.

### Step 4 — Pre-PR Diff Self-Review
Inspect `git diff <base-ref>...HEAD` (and invoke a dedicated code-review skill such as `check` if available):
- Reject leaked `.env` files, API keys, tokens, debug `console.log`/`print` statements, stray build artifacts, or accidental formatting/CRLF churn.
- Verify new UI or behavioral changes have matching test coverage or explicit runtime proof.

### Step 5 — Authorization Gate
- If the user asked only to organize commits locally, **stop here** and report the branch name, commit list, and local check results.
- Proceed to Steps 6–8 when the user authorized pushing, PR creation, CI verification, merging, or deployment.

### Step 6 — Rebase Preflight, Push & PR
- **Preferred**: Invoke the `create-pull-request` skill to handle non-destructive rebase preflight, cross-platform temp PR artifacts, PR Agent block preservation, and publishing.
- **Standalone Fallback** *(if `create-pull-request` is not installed)*:
  1. `git fetch origin --prune`; if behind base, test rebase cleanly (never auto-resolve conflicts; abort and ask user if conflicts arise).
  2. `git push -u origin <branch>` (or confirmed `--force-with-lease` if history changed).
  3. Open/update PR (`gh pr create` or host API) with a 1–2 sentence TL;DR, context/tradeoffs, linked issues, and honest tiered verification.

### Step 7 — CI Watch & Fix Loop
1. Monitor CI checks (`gh pr checks <number> --watch` or equivalent).
2. If any required check fails:
   - Read the actual failing job log (`gh run view <id> --log-failed`).
   - Fix the root cause cleanly, re-run affected local gates, commit/amend per repo history hygiene, push, and update PR text if needed.
   - Re-watch until every required check is green. Never bypass failing CI.

### Step 8 — Merge, Hygiene & Optional Release/Deploy Proof
1. Confirm all required checks pass and no blocking review comments remain.
2. Merge using the repository's standard strategy (`gh pr merge --squash` / `--merge` / `--rebase` — check repo config or ask if ambiguous).
3. Sync local default branch and tidy up stale branches & worktrees:
   ```bash
   git checkout <base-branch>
   git pull --ff-only origin <base-branch>
   git branch -d <feature-branch>
   ```
   - Inspect `git branch --merged <base-branch>` and `git worktree list`; present a concise cleanup table before removing stale linked worktrees (`git worktree remove <path>`) or merged branches (never force-delete `-D` unmerged branches without user confirmation).
   - Verify `git status -sb` is clean.
4. **If deployment or package release was requested**: Execute the target deployment or release workflow, then run live post-deploy smoke checks (HTTP status, health endpoint, live browser check) before reporting completion.
