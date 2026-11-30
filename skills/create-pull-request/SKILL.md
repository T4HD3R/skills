---
name: create-pull-request
description: >-
  Prepare, rebase-preflight, write high-signal engineering PRs, and publish or
  update pull requests on GitHub (including GHE) or Gitea while fail-closed
  preserving PR Agent blocks. Includes tiered P0/P1/P2 PR Agent triage to
  stop infinite drip-feed review loops, plus lockfile parity and review-debt
  checks. Use when asked to open/update a PR or MR, sync/rebase a branch with
  main, inspect rebase conflicts, write PR descriptions, or triage PR Agent
  feedback ("创建PR", "更新PR", "提PR", "拉取主分支rebase",
  "处理PR Agent反馈", "解决挤牙膏评审").
license: MIT
compatibility: >-
  Requires git, Python 3.9+, bash (for rebase preflight), and gh CLI (for GitHub) or GITEA_TOKEN (for Gitea).
metadata:
  author: T4HD3R
  version: "1.1.0"
---

# Create Pull Request

Turn completed branch changes into a crisp, reviewer-friendly PR that a teammate can understand in 30 seconds, while safely syncing with the base branch, preserving PR Agent sections, and publishing to GitHub (including GHE) or Gitea.

`<skill-dir>` refers to the directory containing this `SKILL.md`. Always invoke helper scripts via their absolute paths under `<skill-dir>`.

## Non-Negotiable Rules

1. **Never overwrite PR Agent blocks**: When updating an existing PR, always publish through `<skill-dir>/scripts/pr_publish.py`. It fetches the live body and preserves PR Agent sections fail-closed; abort if boundaries cannot be verified.
2. **Never auto-resolve rebase conflicts**: Never run `git rebase --continue`, `git rebase --skip`, or `git checkout --ours/--theirs`. Preflight conflicts first, report them with human-readable commits (dates, authors, titles — never bare SHAs), and wait for the user's decision.
3. **Never force-push without explicit confirmation**: Always ask before rewriting pushed history (`amend` / `rebase`), and only push with `--force-with-lease` — never `--force`.
4. **Never fabricate verification**: Strictly separate live E2E/runtime verification from unit/static checks. State gaps honestly; use `--draft` when required checks or critical verification are missing.
5. **Never leak credentials**: Read `GITEA_TOKEN` strictly from environment variables. Never print tokens or write them to files or PR descriptions.

---

## Workflow

### Step 0 — Repo, Template & Language Detection

Run from repository root (`git rev-parse --show-toplevel`):

1. **Working Tree & Atomic Commits**: Verify `git status --porcelain` is clean. If uncommitted changes remain and organizing them is authorized, group them into logical atomic commits following Conventional Commits; stage explicit file paths (`git add <path>`, never `git add -A` / `.` / `-a`) and let git hooks run without bypassing them.
2. **Git Anchors**: Confirm not in detached HEAD and not inside `rebase-merge` / `rebase-apply`. Resolve `<base-ref>` (`origin/HEAD` -> `origin/main` -> `origin/master`) and `<base-branch>` (`main` / `master`). Never rebase shared branches (`main`, `master`, `release/*`).
3. **Language & Repo Template Detection**:
   - Inspect `git log -n 10 --oneline`, `CONTRIBUTING.md`, existing `.github/PULL_REQUEST_TEMPLATE.md` (or `.gitea/PULL_REQUEST_TEMPLATE.md`), and the user's request language.
   - Match the repository's primary language (English for English/OSS repos; Chinese for Chinese team repos) unless the user requests otherwise.
   - If the repo provides a PR template, satisfy its required headings/checkboxes while keeping prose concise and non-repetitive.
4. **Scope, Review-Debt & Lockfile Check**:
   - Inspect `git diff --stat <base-ref>...HEAD`. If the diff exceeds ~500 net non-generated lines across unrelated concerns, flag a gentle split recommendation before publishing.
   - **Zero Review Debt**: Verify non-obvious state transitions, thresholds, and workarounds carry concise intent comments so human reviewers do not have to guess why code exists.
   - **Lockfile Parity**: Whenever `package.json` (or `pyproject.toml`/`Cargo.toml`) changes dependencies, ensure the lockfile is regenerated and verified frozen (e.g., `pnpm install --frozen-lockfile`, `npm ci`, `uv lock --check`) — never leave stale lockfile entries behind.

### Step 1 — Sync & Non-Destructive Rebase Preflight

```bash
git fetch origin --prune
```

- If `git merge-base --is-ancestor <base-ref> HEAD` holds, skip rebase.
- Otherwise run a dry-run preflight in an isolated worktree:

```bash
bash <skill-dir>/scripts/rebase_preflight.sh . origin <base-ref>
```

- Exit `0`: Rebase current branch onto `<base-ref>` (`git rebase <base-ref>`). If an unexpected conflict occurs, immediately `git rebase --abort` and report.
- Exit `2`: Report each conflict with file path, conflict type, ours/theirs commits (date, author, subject — no bare SHAs), options, and tradeoffs. Explicitly state that the current branch is untouched and wait for user guidance.
- Exit `1`: Report the preflight error and stop.

### Step 2 — Branch Name & PR Title

- **Branch**: `type/short-kebab-case` (`feat`, `fix`, `refactor`, `perf`, `test`, `docs`, `build`, `ci`, `chore`, `revert`). Propose a rename for non-conforming local branches; never rename already-pushed branches without confirmation.
- **Title**: `type(scope): concise user-visible outcome` (<= 72 characters recommended), written in the target repo language and summarizing the entire PR rather than the last commit.

### Step 3 — Staff-Engineer PR Description (30-Second Rule)

Ground every claim in `git diff <base-ref>...HEAD` and observed command/runtime output. See `<skill-dir>/references/pr-template.md` for clean English and Chinese examples.

1. **TL;DR (Top 1–2 sentences)**: State the user- or system-visible outcome and why this PR exists.
2. **Context & Root Cause / User Flow**:
   - Bugs/perf: what scenario triggers the failure, user impact, and proven root cause.
   - Features: who uses it, how it works, and expected behavior.
   - Link issues when applicable (`Fixes #123`, `Closes #123`, `Refs #123`).
3. **Approach & Key Tradeoffs**: Explain *why this design* and *what alternatives were rejected* by module or decision — never paste a file-by-file diff recap or internal identifier soup. Omit empty sections.
4. **Visual Proof** *(UI changes only)*: Include a concise Before/After table or screenshot links covering desktop/mobile or theme states.
5. **Migration, Breaking Changes & Rollback** *(only when applicable)*: Call out schema migrations, new env vars, feature flags, or rollback steps.
6. **Verification (Tiered & Honest)**:
   - List **real E2E / live runtime checks** first (services started, real browser/desktop automation or manual flows executed, exact observed behavior).
   - List **automated checks** (`lint`, `typecheck`, `test`, `build`) with exact scope, and explicitly note any gaps.
7. **Reviewer Focus** *(complex PRs only)*: Name 1–2 concrete decisions or entry points needing human judgment; never write generic filler like "please check edge cases".

Write the title and body to cross-platform temp files (using OS temp dir such as `$TMPDIR`, `%TEMP%`, or Python `tempfile.gettempdir()` — never hardcoding `/tmp` on Windows) and validate mechanically:

```bash
python <skill-dir>/scripts/pr_check.py \
  --title-file <title-file> \
  --body-file <body-file> \
  --branch <branch>
```

### Step 4 — Push & Publish (GitHub / GHE / Gitea)

1. Push the branch (`git push -u origin <branch>`, or confirmed `git push --force-with-lease origin <branch>`).
2. Probe target platform and check for an existing open PR:

```bash
python <skill-dir>/scripts/pr_publish.py \
  --base <base-branch> \
  --head <branch> \
  --check
```

3. Present the PR title, TL;DR, and create/update target to the user unless they already explicitly authorized direct PR publication in this turn.
4. Before updating an existing PR, you may run `--dry-run` to confirm `preserved_pr_agent` is `true`.
5. Publish (add `--draft` when incomplete or blocked, and `--platform auto|github|gitea` if custom-hosted GHE needs explicit routing):

```bash
python <skill-dir>/scripts/pr_publish.py \
  --base <base-branch> \
  --head <branch> \
  --title-file <title-file> \
  --body-file <body-file>
```

6. If network or auth errors occur, surface the exact error alongside the temp file paths and compare URL; never swallow failures.

### Step 5 — Tiered PR Agent Stop-Loss & Anti-Drip-Feed Protocol

Automated reviewers (especially PR Agent / LLM bots) often drip-feed 3 issues per push endlessly, invent speculative edge cases, or keep nitpicking the same heuristic across rounds. Break the loop systematically:

1. **Batch-Triage Every Bot Comment Against Source & Contracts**:
   Classify the entire active round into three buckets before editing anything:
   - **`P0 — Must Fix`**: Proven bug, data loss, security flaw, broken contract, or CI blocker.
   - **`P1 — Worth Fixing`**: Real maintainability risk or missing test/lockfile parity that pays for itself cleanly.
   - **`P2 — Decline (Wontfix)`**: Over-engineering, speculative defense against impossible internal states, or false positive disproved by code/contract evidence.
   Present the `P0 / P1 / P2` table to the user when judgment is needed, explicitly stating why `P2` items are skipped.
2. **2-Round Convergence Circuit-Breaker**:
   - Fix all accepted `P0/P1` items in **one consolidated root-cause pass** instead of chasing drips one by one.
   - **Stop-Loss Rule**: If 2 consecutive rounds flag edge cases on the same heuristic or fallback branch, **stop patching the branch** — step back and simplify or harden the upstream contract to eliminate the branch altogether.
3. **Clean History**:
   - Independent new fix -> new atomic Conventional Commit.
   - Fix to an earlier commit -> `amend` (if HEAD) or `fixup` via `git rebase -i` (without bypassing commit hooks).
4. **Re-Verify & Refresh PR Body**: Re-run affected checks, rewrite the body file to reflect the **final clean state** (no multi-round diary), re-run `pr_check.py`, push, and update via `pr_publish.py`. Report the final `P0/P1/P2` disposition table.

## Resources

- `<skill-dir>/scripts/rebase_preflight.sh` — Non-destructive worktree rebase conflict preflight.
- `<skill-dir>/scripts/pr_check.py` — Mechanical validation for PR title, branch name, length, and placeholders.
- `<skill-dir>/scripts/pr_publish.py` — Cross-platform GitHub / GHE / Gitea PR publisher with fail-closed PR Agent block preservation and `--body-file` safety.
- `<skill-dir>/references/pr-template.md` — High-signal PR examples (English, Chinese, UI, conflict reporting).
