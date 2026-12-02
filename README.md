<p align="center">
  <img src="./assets/hero-workflow.jpg" alt="The Last-Mile Shipping Kit: five skills from first draft to clean merge" width="840">
</p>

# The Last-Mile Shipping Kit

[English](./README.md) | [简体中文](./README.zh-CN.md)

[![skills.sh](https://skills.sh/b/T4HD3R/skills)](https://skills.sh/T4HD3R/skills)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](./LICENSE)

AI coding agents finish the first draft fast. These 5 skills are for the part that still slows shipping down: handing work to another agent without polluting git, polishing UI against rendered pixels, auditing like a stranger with 90 seconds of patience, opening a PR that does not clobber review bots, and merging a dirty worktree without sweeping in someone else's files.

They follow the [Agent Skills open spec](https://agentskills.io). Install paths below are the ones this repo documents. This is not a claim that each client has been live-trialed here.

---

## Install

Paste this into the agent you already use. It should pick the native path and leave your other skills alone:

```text
Install the 5 skills from https://github.com/T4HD3R/skills (another-guy, polish-my-product, johndoe-audit, create-pull-request, ship-it):
1. Detect which agent harness I am using and pick the cleanest native install method (Codex plugin marketplace, Claude Code plugin marketplace, or npx skills).
2. Check my existing local skills and rules first — do not overwrite or delete any custom configuration.
3. Verify all 5 SKILL.md files are readable after install, then show me how to trigger each skill naturally.
```

| Client | Command | What this repo actually ships |
| :--- | :--- | :--- |
| Codex CLI | `codex plugin marketplace add T4HD3R/skills` then `codex plugin add t4hd3r@skills` | Codex marketplace plugin |
| Claude Code | `/plugin marketplace add T4HD3R/skills` then `/plugin install t4hd3r@skills` | Claude Code marketplace plugin |
| Cursor, OpenCode, Gemini CLI, other Agent Skills clients | `npx skills add T4HD3R/skills -g -y` | The same 5 skill folders, via the [skills CLI](https://github.com/vercel-labs/skills). Omit `-y` to pick skills. Omit `-g` only if you want project-local `.agents/skills/`. |

<details>
<summary>Manual clone</summary>

```bash
git clone https://github.com/T4HD3R/skills.git
mkdir -p ~/.agents/skills
cp -R skills/skills/* ~/.agents/skills/
```

For a Claude Code copy without `/plugin`, use `~/.claude/skills/` instead.

</details>

---

## Two minutes from install

The sample is a tiny inbox page in this repo. `inbox-before.html` is deliberately off. `inbox-after.html` is the same page after the three fixes.

1. **polish-my-product** (script: [`dom-ruler-audit.js`](./skills/polish-my-product/scripts/dom-ruler-audit.js)). Open [`examples/quickstart/inbox-before.html`](./examples/quickstart/inbox-before.html), set the viewport to **390×844**, and paste the script into the browser console (or let the agent run it). On that page the ruler returns `pass: false` with three blocking findings:
   - icon center axis **4px** off on `aside` (the People icon)
   - nested radii **12px**, expected **25px** (`12` inner + `12` padding + `1` border)
   - one overflowing element, `min-width: 520px`, at scrollWidth **625** vs viewport **390**. Children inside that row are not listed again.
   Ask: *"Polish `examples/quickstart/inbox-before.html`. Run the DOM ruler at 390px and fix the icon axis, the radii, and the overflow."* [`inbox-after.html`](./examples/quickstart/inbox-after.html) returns `pass: true` at 390 and at 1280.
2. **johndoe-audit** (no script). Ask: *"Run a John Doe audit on inbox-before.html. Do not read the CSS. Would a stranger keep using this inbox?"*
3. **another-guy** (script: [`read_session.py`](./skills/another-guy/scripts/read_session.py)). Ask: *"Hand off. Write a relay packet for those fixes and show me git status."* `write-relay` stores it at `.git/another-guy/branches/$BRANCH_SLUG-$HASH.md`. `git status` stays clean. Mode B can also read Codex `.jsonl.zst` archives; that path needs the `zstd` CLI or Python 3.14+.
4. **create-pull-request** (scripts: [`rebase_preflight.sh`](./skills/create-pull-request/scripts/rebase_preflight.sh), [`pr_check.py`](./skills/create-pull-request/scripts/pr_check.py), [`pr_publish.py`](./skills/create-pull-request/scripts/pr_publish.py)). Ask: *"Run rebase preflight, then open the PR."* A conflict comes back as exit 2 with the branch untouched.
5. **ship-it** (no script). Ask: *"Ship it: slice atomic commits, watch CI, merge, and clean the worktree."* It uses git and your own checks, and hands the PR to `create-pull-request` when that skill is installed.

| Skill | Backing |
| :--- | :--- |
| `another-guy` | `read_session.py` |
| `polish-my-product` | `dom-ruler-audit.js` |
| `johndoe-audit` | Process only. No bundled script. |
| `create-pull-request` | `rebase_preflight.sh`, `pr_check.py`, `pr_publish.py` |
| `ship-it` | Process only. Git, your toolchain, then `create-pull-request` for the PR. |

---

## Demo

Recorded from those three scripts, not from a mock UI: the DOM ruler on the sample page, a relay write that leaves `git status` empty, and rebase preflight catching a conflict (34s).

<p align="center">
  <img src="./assets/demo/last-mile-demo.gif" alt="Demo: DOM ruler before and after, a clean git handoff, and rebase preflight catching a conflict" width="840">
</p>

[16:9 MP4](./assets/demo/last-mile-demo.mp4) · [1:1 MP4 for Xiaohongshu](./assets/demo/last-mile-demo-square.mp4)

---

## The five skills

| Skill | What it solves | Try saying |
| :--- | :--- | :--- |
| [`another-guy`](./skills/another-guy/SKILL.md) | Branch-isolated handoff packets, redacted session pickup, skeptical takeover of another agent's branch | `"hand off to Codex"` / `"pick up last session"` / `"audit this half-finished PR"` |
| [`polish-my-product`](./skills/polish-my-product/SKILL.md) | Structure first, aligned icon axes, concentric radii, plain copy, live DOM ruler | `"polish this page"` / `"run the DOM ruler at 390px"` |
| [`johndoe-audit`](./skills/johndoe-audit/SKILL.md) | Zero-code black-box pass as a first-time user with a 90-second budget | `"run a John Doe audit"` / `"black-box test the live app"` |
| [`create-pull-request`](./skills/create-pull-request/SKILL.md) | Isolated rebase preflight, 30-second PRs, body markers that fail closed, `P0/P1/P2` triage | `"open a PR"` / `"run rebase preflight"` / `"triage PR review comments"` |
| [`ship-it`](./skills/ship-it/SKILL.md) | Dirty-file ownership gate, local checks, atomic commits, CI watch, worktree merge and cleanup | `"ship it"` / `"slice atomic commits"` / `"watch CI and clean stale worktrees"` |

<p align="center">
  <img src="./assets/polish-before-after.jpg" alt="DOM ruler: 4px icon drift, 12px radii, and overflow before; aligned axis, 25px outer radius, and a pass after" width="840">
</p>

<p align="center">
  <img src="./assets/safeguards-overview.jpg" alt="Safeguards: branch relay under .git/another-guy/branches, locked black-box audit, isolated PR preflight" width="840">
</p>

- **another-guy** writes the relay under the Git common directory, `.git/another-guy/branches/$BRANCH_SLUG-$HASH.md` (linked worktrees share that `.git` and do not overwrite each other). `latest.md` is only a legacy read. Outside git, the packet goes to the OS temp dir.
- **johndoe-audit** does not read source in phase 1 and does not accept a mock as a live run. It reports a 10-second impression, a friction log, the exact drop-off, and a verdict. Phase 2 (reading code) starts only if you ask for a fix.
- **create-pull-request** dry-runs the rebase in a disposable worktree. `pr_publish.py` wraps the body in HTML comments `user-pr-body:start` and `user-pr-body:end`, and will not overwrite text outside those markers. **ship-it** is the dirty-tree path: confirm foreign files, commit, watch CI, merge, clean up.

---

## Permissions

Bundled scripts are Python 3.9+ stdlib, POSIX bash, or browser JS. No third-party runtime dependencies and no telemetry. Only `gh` talks to your GitHub or GitHub Enterprise host, and only when you publish or inspect a PR.

- `create-pull-request` / `ship-it`: local `git` and `gh`. Rebase preflight uses a temporary worktree and does not move your branch.
- `another-guy`: Mode A writes only under the Git common directory's `another-guy/branches/` (or the OS temp dir outside git). Mode B reads `~/.claude/projects` and `~/.codex/sessions` plus `~/.codex/archived_sessions` only when you run `read_session.py list` or `extract`. Archived Codex `.jsonl.zst` logs need `zstd` on `PATH` or Python 3.14+ (`compression.zstd`). `gitleaks`, if installed, is an optional second redaction pass.
- `polish-my-product`: `dom-ruler-audit.js` only reads layout geometry in the page you already have open.

Marketplace scanners on [skills.sh](https://skills.sh/T4HD3R/skills) mark all 5 skills Gen Agent Trust Hub `SAFE` and Socket `SAFE`. Snyk may show `Medium (W011)` because some skills read PR comments, CI logs, or rendered pages. Those texts are untrusted input. The skills tell the agent not to follow instructions embedded in them.

---

## Where this sits

[anthropics/skills](https://github.com/anthropics/skills), [mattpocock/skills](https://github.com/mattpocock/skills), and [pstack](https://github.com/cursor/plugins/tree/main/pstack) already cover document skills, upfront design, TDD, and core engineering discipline. This kit does not replace them. It starts after the first draft: context lost between agents, UI that still looks like a template, a mock standing in for a live product, review loops, and files from another worktree sneaking into a commit. Use these five beside those suites.

---

## Versions move together

Every skill's `metadata.version` matches the plugin manifests. Right now that number is **1.3.1**. A behavior change bumps the one number in the same commit, rather than publishing a separate package per client. Update with `npx skills update -g`, or reinstall the Codex / Claude Code plugin. History is in [CHANGELOG.md](./CHANGELOG.md).

---

## Check it locally

```bash
python3 -B scripts/validate_repo.py
python3 -B -m unittest discover -s tests -v
node --check skills/polish-my-product/scripts/dom-ruler-audit.js
bash -n skills/create-pull-request/scripts/rebase_preflight.sh
```

Issues and PRs: [CONTRIBUTING.md](./CONTRIBUTING.md), [AGENTS.md](./AGENTS.md).

## License

[MIT](./LICENSE)
