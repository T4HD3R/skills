<p align="center">
  <img src="./assets/hero-workflow.jpg" alt="The Last-Mile Shipping Kit workflow" width="840">
</p>

# The Last-Mile Shipping Kit

[English](./README.md) | [简体中文](./README.zh-CN.md)

[![skills.sh](https://skills.sh/b/T4HD3R/skills)](https://skills.sh/T4HD3R/skills)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](./LICENSE)

AI coding agents write the first 80% fast. What slows shipping down is the last 20%. These are the 5 Agent Skills I use daily after the first draft is done: cross-agent handoff and audits, optical UI polish, zero-code black-box testing, safe PR publishing, and atomic multi-worktree merges.

Every skill works standalone and follows the [Agent Skills open spec](https://agentskills.io) across **Codex CLI**, **Claude Code**, **Cursor**, **OpenCode**, **Gemini CLI**, and other compatible harnesses.

---

## Install

### Easiest way: ask your agent to install it

Paste this prompt into your coding agent so it picks the native install path without touching your existing setup:

```text
Install the 5 skills from https://github.com/T4HD3R/skills (another-guy, polish-my-product, johndoe-audit, create-pull-request, ship-it):
1. Detect which agent harness I am using and pick the cleanest native install method (Codex plugin marketplace, Claude Code plugin marketplace, or npx skills).
2. Check my existing local skills and rules first — do not overwrite or delete any custom configuration.
3. Verify all 5 SKILL.md files are readable after install, then show me how to trigger each skill naturally.
```

### Codex CLI

```bash
codex plugin marketplace add T4HD3R/skills
codex plugin add t4hd3r@skills
```

### Claude Code

```text
/plugin marketplace add T4HD3R/skills
/plugin install t4hd3r@skills
```

### Universal (`npx skills`)

Works with Cursor, OpenCode, Gemini CLI, and other agents. Install globally (`-g`) with `-y` to install all 5 skills non-interactively while keeping your current project directory clean (omit `-y` to pick individual skills interactively; omit `-g` only if you want project-local `.agents/skills/` and `skills-lock.json`):

```bash
npx skills add T4HD3R/skills -g -y
```

<details>
<summary>Manual clone / offline install</summary>

```bash
git clone https://github.com/T4HD3R/skills.git
mkdir -p ~/.agents/skills
cp -R skills/skills/* ~/.agents/skills/
```

*(For Claude Code manual installs without `/plugin`, copy into `~/.claude/skills/` instead.)*

</details>

---

## What's Included

| Skill | What it solves | Try saying |
| :--- | :--- | :--- |
| [`another-guy`](./skills/another-guy/SKILL.md) | Branch-isolated zero-pollution handoff packets, redacted session pickup, and skeptical audits of another agent's branch | `"hand off to Codex"` / `"pick up last session"` / `"audit this half-finished PR"` |
| [`polish-my-product`](./skills/polish-my-product/SKILL.md) | Removes template feel: structure first, aligned icon axes, concentric radii, plain copy, and live DOM ruler checks | `"polish this page"` / `"run the DOM ruler on alignment and radii"` |
| [`johndoe-audit`](./skills/johndoe-audit/SKILL.md) | Zero-code, no-mock black-box test as a skeptical first-time user with a 90-second patience budget | `"run a John Doe audit"` / `"black-box test the live app without reading code"` |
| [`create-pull-request`](./skills/create-pull-request/SKILL.md) | Isolated worktree rebase preflight, 30-second PRs, managed body markers that protect external/bot edits fail-closed, and `P0/P1/P2` review triage | `"open a PR"` / `"run rebase preflight"` / `"triage PR review comments"` |
| [`ship-it`](./skills/ship-it/SKILL.md) | Multi-worktree dirty-file ownership gate, local quality gates, atomic commits, CI watch, and safe worktree merge & cleanup | `"ship it"` / `"slice atomic commits"` / `"watch CI, merge, and clean stale worktrees"` |

---

## Visual Overview

### 1. Measure Rendered Pixels, Not CSS Guesses (`polish-my-product`)

<p align="center">
  <img src="./assets/polish-before-after.jpg" alt="Before and after DOM optical alignment ruler comparison" width="840">
</p>

Includes [`dom-ruler-audit.js`](./skills/polish-my-product/scripts/dom-ruler-audit.js) (zero dependencies) to evaluate actual rendered coordinates inside Playwright, Chrome DevTools, or the browser console:
- Flags vertical icon center-axis drift (`> 1px`), `1–6px` leading-edge near-misses (measured against parent content boxes so full-width blocks inside padded containers are never missed), non-concentric nested border radii (`R_outer = R_inner + padding + border`), `390px` horizontal overflow with root-cause hints (`min-width`, `nowrap`, wide elements) and actionable selectors, nested interactive elements, and missing input placeholders.
- Pairs pixel checks with copy and interaction craft: plain user-facing labels instead of leaked schema or raw timezone strings, honest empty/stale/error states, and zero vertical height jump when switching tabs.

### 2. Three Built-In Safeguards (`another-guy` · `johndoe-audit` · `create-pull-request` / `ship-it`)

<p align="center">
  <img src="./assets/safeguards-overview.jpg" alt="Three safeguards: clean git handoff, locked black-box audit, and isolated PR shipping" width="840">
</p>

- **`another-guy` (Handoff & Skeptical Takeover)**
  - **Outbound (Mode A — Primary Path)**: Uses [`read_session.py`](./skills/another-guy/scripts/read_session.py) `write-relay` to write goals, verified progress, and ruled-out dead ends into branch-isolated files under `<git-common-dir>/another-guy/branches/` (plus timestamped archives) — safe for concurrent worktrees while leaving `git status` clean.
  - **Inbound (Mode B — Fallback Pickup)**: Reads the branch relay packet first; when none exists, `read_session.py` extracts Claude Code / Codex CLI logs (including streaming `.jsonl.zst` archives) or exported transcripts scoped strictly to `--cwd .` (exact match outside Git), applying compact best-effort structural redaction (RFC 3986 URI passwords, PEM keys, common provider token prefixes, auth headers, and `KEY=VALUE` assignments) plus an automatic `gitleaks` second pass when installed.
  - **Skeptical Takeover (Mode C)**: Treats another agent's PR summary and test claims as unverified hypotheses, audits against actual `git diff` and runtime behavior, and delivers a `Keep / Targeted Patch / Rebuild From Scratch` verdict.

- **`johndoe-audit` (90-Second Black-Box Audit)**
  - **Phase 1 locks out source code and rejects mocks**: Boots the live app or runs the public README install in an empty directory outside the repo, then reports *10-Second Impression -> Chronological Friction Log -> Exact Drop-Off Point -> Verdict Card*.
  - Only switches to Engineer Mode (Phase 2) if you ask to fix findings, reporting **Unit/Static**, **Live E2E**, and **Uncovered Boundaries** separately.

- **`create-pull-request` & `ship-it` (Clean Separation of Duties)**
  - **Non-overlapping triggers**: `ship-it` handles dirty working trees end-to-end (explicit confirmation gate for foreign/untracked/sensitive files -> local checks -> atomic commits -> CI watch -> worktree-aware merge & cleanup); `create-pull-request` focuses on PR quality (isolated worktree [`rebase_preflight.sh`](./skills/create-pull-request/scripts/rebase_preflight.sh) -> [`pr_check.py`](./skills/create-pull-request/scripts/pr_check.py) -> [`pr_publish.py`](./skills/create-pull-request/scripts/pr_publish.py) on GitHub / GitHub Enterprise via `gh` CLI using invisible `<!-- user-pr-body:start/end -->` markers so manual edits and review bot sections outside the markers are never silently overwritten).
  - **Review Stop-Loss**: Batch-triages human or automated review bot rounds into `P0 (Must Fix) / P1 (Worth Fixing) / P2 (Decline with evidence)` and triggers a 2-round stop-loss rule to simplify upstream contracts instead of piling on defensive patches.

---

## Security & Permissions

All bundled scripts are plain, inspectable Python 3.9+ stdlib, POSIX Bash, or browser JS with **zero third-party runtime dependencies** and **zero telemetry or external network calls** (only `gh` CLI talks to your configured GitHub / GitHub Enterprise host when you publish or inspect a PR):

- **Local tools & paths touched**:
  - `create-pull-request` / `ship-it`: runs local `git` and `gh` CLI inside your repository (rebase preflight runs in a disposable temporary worktree and never modifies your branch).
  - `another-guy`: Mode A writes only to `<git-common-dir>/another-guy/branches/` (or OS temp outside Git); Mode B reads `~/.claude/projects` and `~/.codex/{sessions,archived_sessions}` locally only when you explicitly invoke `read_session.py list` / `extract`, and optionally pipes output through local `gitleaks` if installed.
  - `polish-my-product`: `dom-ruler-audit.js` is read-only DOM geometry measurement executed inside your browser session.
- **Why marketplace scanners may show a `Medium` warning**: Automated scanners on [skills.sh](https://skills.sh/T4HD3R/skills) (where all 5 skills pass Gen Agent Trust Hub `SAFE` and Socket `SAFE`) flag `Snyk: Medium (W011)` because `create-pull-request`, `ship-it`, `another-guy` Mode C, and browser audits intentionally read external PR comments, CI logs, or rendered web pages. Each skill explicitly instructs agents to treat external text as untrusted data and never execute embedded instructions.

---

## Why I Built These

Great suites like [`mattpocock/skills`](https://github.com/mattpocock/skills) and [`pstack`](https://github.com/cursor/plugins/tree/main/pstack) already cover upfront alignment, TDD, and core engineering discipline well. I did not want to reinvent them.

In my own day-to-day work, the friction showed up right after the first draft: losing context when switching agents, UIs that still felt like templates, mock tests hiding broken live flows, endless PR review loops, and stray worktree files sneaking into commits. I distilled those recurring failure modes into 5 small, composable skills that pair cleanly with any upstream workflow.

---

## Local Verification

All scripts use Python 3.9+ stdlib only (no pip dependencies) and zero-dependency browser JS:

```bash
python3 -B scripts/validate_repo.py
python3 -B -m unittest discover -s tests -v
node --check skills/polish-my-product/scripts/dom-ruler-audit.js
bash -n skills/create-pull-request/scripts/rebase_preflight.sh
```

Issues and PRs are welcome — see [CONTRIBUTING.md](./CONTRIBUTING.md) and [AGENTS.md](./AGENTS.md).

## License

[MIT](./LICENSE)
