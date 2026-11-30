# T4HD3R Agent Skills — The Last-Mile Production Finishing Kit

[English](./README.md) | [简体中文](./README.zh-CN.md)

**AI coding agents are great at writing the first 80%. This 5-skill suite gets you across the brutal last mile.**

Built and battle-tested across real multi-agent daily workflows on **OpenAI Codex CLI**, **Claude Code**, **Antigravity**, **Cursor**, **OpenCode**, **Gemini CLI**, and any client following the [Agent Skills specification](https://agentskills.io).

---

## Why This Suite Exists (And Why Only 5 Skills)

We have zero interest in reinventing the wheel. Brilliant open-source suites like [`mattpocock/skills`](https://github.com/mattpocock/skills) and [`poteto/pstack`](https://github.com/cursor/plugins/tree/main/pstack) already nail upstream planning, TDD loops, and single-agent architecture discipline.

**This toolkit starts where those leave off** — the messy reality *after* an agent says *"Done!"*:

| Ecosystem | Sweet Spot | What It Owns |
| :--- | :--- | :--- |
| **`mattpocock/skills`** | **0 → 1 Planning & TDD** | Interview specs (`/grill-me`), ticket breakdown (`/implement-spec`), red-green-refactor (`/tdd`) |
| **`poteto/pstack`** | **1 → 80 Core Engineering** | Architecture planning (`/architect`), root-cause debugging (`/hunt`), anti-slop discipline (`/poteto-mode`) |
| **`T4HD3R/skills` (This Repo)** | **80 → 100 Last Mile** | Skeptical cross-agent takeover (`another-guy`), ruler-grade UI polish (`polish-my-product`), 90s stranger black-box QA (`johndoe-audit`), anti-drip-feed PRs (`create-pull-request`), and multi-worktree shipping (`ship-it`) |

```mermaid
flowchart LR
    UP["Upstream Draft<br/>(mattpocock / pstack / any agent)"] --> AG["another-guy<br/>Cross-Harness Pickup & Skeptical Takeover"]
    AG --> PMP["polish-my-product<br/>Ruler Alignment, Honest Copy & State Craft"]
    PMP --> JDA["johndoe-audit<br/>90s Zero-Code Real-Stack Audit"]
    JDA -->|Friction or trust killer| AG
    JDA -->|Stranger passes cold test| SI["ship-it<br/>Worktree Guard -> Gates -> Atomic Commits"]
    SI -->|Rebase preflight & PR| CPR["create-pull-request<br/>30s PR + P0/P1/P2 Bot Stop-Loss"]
    CPR -->|Green CI & merged| DONE["Production Ready"]
    SI -->|Mid-flight handoff| AG
```

Every skill is **100% standalone** and collaborates automatically when installed together.

---

## Quick Install (Every Major Agent)

### Option 1: Codex CLI — Native Marketplace (Recommended for Codex)

This repo ships native `.agents/plugins/marketplace.json` and `.codex-plugin/plugin.json` manifests verified against `codex-cli`:

```bash
codex plugin marketplace add T4HD3R/skills
codex plugin add t4hd3r-engineering-skills@t4hd3r-skills
```

Or run `/plugins` inside interactive Codex to browse and install **T4HD3R Last-Mile Skills**.

Want standalone skills in Codex instead of a plugin bundle?

```bash
npx skills add T4HD3R/skills -a codex -g
# Or install a single skill:
npx skills add T4HD3R/skills --skill another-guy -a codex -g
```

### Option 2: Universal Install via `npx skills` (Works Across Agents)

Install all 5 skills interactively:

```bash
npx skills add T4HD3R/skills
```

Target your harness explicitly (`-g` installs globally across repos):

```bash
npx skills add T4HD3R/skills -a claude-code -g   # Claude Code
npx skills add T4HD3R/skills -a codex -g         # OpenAI Codex CLI
npx skills add T4HD3R/skills -a antigravity -g   # Antigravity
npx skills add T4HD3R/skills -a cursor -g        # Cursor
npx skills add T4HD3R/skills -a opencode -g      # OpenCode
npx skills add T4HD3R/skills -a gemini-cli -g    # Gemini CLI
```

Install just one skill from the kit:

```bash
npx skills add T4HD3R/skills --skill another-guy
npx skills add T4HD3R/skills --skill polish-my-product
npx skills add T4HD3R/skills --skill johndoe-audit
npx skills add T4HD3R/skills --skill create-pull-request
npx skills add T4HD3R/skills --skill ship-it
```

### Option 3: Claude Code Plugin Marketplace

```text
/plugin marketplace add T4HD3R/skills
```

### Option 4: Antigravity Plugin

Import or install directly from `https://github.com/T4HD3R/skills` (auto-detected via root [`plugin.json`](./plugin.json) and `skills/`).

### Option 5: Manual Clone (Any Harness / Offline Air-Gapped Setup)

```bash
git clone https://github.com/T4HD3R/skills.git
cp -R skills/skills/* ~/.agents/skills/
```

| Agent Harness | Global Skill Directory | Project-Local Directory |
| :--- | :--- | :--- |
| **Universal / Cross-Harness** | `~/.agents/skills/` | `.agents/skills/` |
| **OpenAI Codex CLI** | `~/.codex/skills/` | `.agents/skills/` |
| **Claude Code** | `~/.claude/skills/` | `.claude/skills/` |
| **Antigravity** | `~/.gemini/antigravity/skills/` *(or Magpie library)* | `.agents/skills/` |
| **Cursor** | `~/.cursor/skills/` | `.cursor/skills/` |

### Option 6: Let Your Agent Install It (Copy-Paste Prompt)

Too busy to check which directory your harness uses? Paste this straight into **Codex, Claude Code, Antigravity, Cursor, or OpenCode**:

```text
Please install the skills suite from https://github.com/T4HD3R/skills into my active agent harness cleanly:
1. Detect which harness and global/project skill manager I am using (Codex plugin marketplace or ~/.codex/skills, Claude Code plugin or ~/.claude/skills, Antigravity plugin, or ~/.agents/skills via `npx skills`).
2. Inspect what is already installed first — NEVER overwrite, delete, or break my existing skills or AGENTS.md config.
3. Install all 5 skills (`another-guy`, `polish-my-product`, `johndoe-audit`, `create-pull-request`, `ship-it`) using the cleanest native method for this harness.
4. Verify every installed `SKILL.md` is readable, run the repo's zero-dependency validation check if cloned locally, and tell me the exact trigger phrases I can use right away.
```

---

## Empirical Field Guide: What Each Skill Actually Fixes

Every rule and helper script below was forged from real engineering blowups — multi-agent handoff amnesia, "almost aligned" sidebars, mock-passing demos, 5-round PR bot drip-feeds, and accidental foreign-worktree commits.

---

### 1. [`another-guy`](./skills/another-guy/SKILL.md) — Cross-Harness Relay, `.zst` Pickup & Skeptical Takeover

> **The Pain**: You start a deep investigation in Claude Code, hit context limits, switch to Codex CLI, and spend 20 minutes re-explaining dead ends. Worse: you ask a faster model to open a PR, read it, suspect it hallucinated the root cause, and now need a stronger model to audit and take over cleanly without inheriting its blind spots.

- **What It Does**:
  - **Mode A (Outbound Hand Off)**: Writes a compact `<= 150`-line secret-redacted packet to `<git-common-dir>/another-guy/latest.md` — shared across worktrees and harnesses while leaving `git status` **100% clean**.
  - **Mode B (Inbound Pickup)**: Even if the previous agent forgot to hand off, [`read_session.py`](./skills/another-guy/scripts/read_session.py) discovers recent sessions across **Claude Code**, **OpenAI Codex CLI** (both live `.jsonl` and up to 40+ MB archived `.jsonl.zst` via streaming decompression), and **Antigravity**, strips injected system boilerplate, redacts secrets, and cross-checks claims against real `git` state.
  - **Mode C (Skeptical Takeover)**: Treats a prior agent's PR, diagnosis, or patch as an **unverified hypothesis**. Separates original user intent from agent drift, fact-checks every claim against source and runtime, and outputs a crisp **`Keep` / `Targeted Patch` / `Rebuild From Scratch`** verdict.

#### Anonymized Case: Rescuing a Half-Baked Bugfix PR Across Harnesses

| Before `another-guy` | After `another-guy` (`Mode B + Mode C`) |
| :--- | :--- |
| Agent A fixed a timezone billing bug on a feature branch and claimed *"all unit tests pass"*. Agent B trusted the summary, built on top of it, and missed that the fix only patched display formatting while leaving backend settlement math broken. | Agent B ran `read_session.py extract --harness codex --latest`, recovered the user's original requirement, diffed `origin/main...HEAD`, exposed that Agent A's test mocked the calculator, issued a **`Rebuild From Scratch`** verdict, and fixed the shared domain rule once. |

**Real Output Slice** (`python -B skills/another-guy/scripts/read_session.py extract --harness codex --latest --cwd .`):

```markdown
# Cross-Harness Session Digest (codex)
- **Session ID**: `01a21b6c-cf49-7b41-a1b8-c399d81bc8eb`
- **Workspace**: `/workspace/billing-engine`
- **Source**: `~/.codex/archived_sessions/2026/11/rollout-2026-11-27-01a21b6c.jsonl.zst`

## Conversation Turns (Secret-Redacted)
### USER
PR review says settlement recovery undercounts half-hour boundaries when token [REDACTED_KEY] is rotated. Check real inputs before patching.

### ASSISTANT
Updated `src/settlement/recovery.ts`; unit tests pass (14/14).

## Touched Files Observed
- `src/settlement/recovery.ts`
- `tests/recovery.mock.test.ts`
```

- **Try saying**: `"hand off to Codex"` / `"pick up my last Claude session"` / `"audit Codex's PR and verify if it fixed the root cause"` / `"交棒"` / `"接棒"` / `"重审另一个Agent的方案"`

---

### 2. [`polish-my-product`](./skills/polish-my-product/SKILL.md) — Ruler-Level Optical Polish & Honest Product Copy

> **The Pain**: AI-generated UIs look good in a 2-second glance, then fall apart the moment a designer opens DevTools: leading sidebar icons wobble by 3px, nested cards share identical corner radii, tabs make the whole hero jump vertically, internal jargon like *"Shanghai Time"* or *"not latest"* leaks to users, and multi-sentence guidance is dumped in unreadable muted gray text.

- **What It Does**:
  - **Structure Before Paint + Anti-Broken-Window Rule**: Fixes reading order and density first; respects repo contracts without letting ugly legacy screens lower the bar for new UI.
  - **Optical & Ruler Rigor**: Enforces fixed icon slots (`<= 1px` vertical center-axis drift), concentric nested border radii (`R_outer = R_inner + padding + border`), `tabular-nums`, and zero height jump on tab switch.
  - **Honest Human Copy**: Kills raw IANA timezone strings (*"Shanghai Time"* -> *"Beijing Time"*), engineering schema jargon, vague *"network issue"* / *"not latest"* error states, and flat walls of muted-gray copy.
  - **Electronic DOM Ruler**: Injects [`dom-ruler-audit.js`](./skills/polish-my-product/scripts/dom-ruler-audit.js) into Playwright, Chrome DevTools MCP, or any browser console to measure real rendered pixels across 4 viewports (`1440x900`, `1100x760`, `820x760`, `390x844`) and light/dark modes.

#### Anonymized Case: Turning an "AI Template" Console Into Production Craft

| Before `polish-my-product` | After `polish-my-product` |
| :--- | :--- |
| Sidebar icons shifted horizontally between narrow & wide icons (`deltaPx: 3.4`), tooltips leaked raw `"Asia/Shanghai"` strings, empty-data states blamed `"network error"`, and metric definitions sat in a 12-line gray paragraph. | Fixed `w-5 h-5` centered icon slots (`deltaPx: 0.0`), aligned nested cards to concentric `16px/8px` radii, rewrote status banners to distinguish missing vs stale vs failed requests, and split definitions into scannable bold-key groups. |

**Real Output Slice** (JSON returned by [`dom-ruler-audit.js`](./skills/polish-my-product/scripts/dom-ruler-audit.js)):

```json
{
  "viewport": { "width": 390, "height": 844, "scrollWidth": 412, "hasHorizontalOverflow": true },
  "summary": {
    "horizontalOverflowCount": 1,
    "verticalIconAxisMismatchCount": 1,
    "leadingEdgeNearMissCount": 2,
    "nonConcentricRadiiCount": 1,
    "missingPlaceholderCount": 1,
    "missingOverscrollContainCount": 1,
    "nestedInteractiveCount": 0
  },
  "pass": false,
  "verticalIconAxes": [
    { "container": "aside.nav-rail", "itemCount": 6, "minCenterX": 26.5, "maxCenterX": 29.9, "deltaPx": 3.4 }
  ],
  "nonConcentricRadii": [
    { "parent": "div.card-shell", "child": "div.inner-badge", "outerR": 12, "innerR": 12, "pad": 12, "expectedOuterR": 24 }
  ]
}
```

- **Try saying**: `"polish my product"` / `"check icon alignment and concentric radii"` / `"clean up AI slop and jargon"` / `"去AI味"` / `"光学对齐"`

---

### 3. [`johndoe-audit`](./skills/johndoe-audit/SKILL.md) — 90-Second Zero-Code Real-Stack Black-Box Audit

> **The Pain**: When you ask an agent to test what it just built, it reads `src/`, discovers a fallback mock or local flag, rationalizes why a broken screen *"probably works in prod"*, and prints a glowing report. Real strangers clicking your link from X or GitHub don't read `src/` — they just close the tab in 20 seconds.

- **What It Does**:
  - **The Zero-Code Firewall (Phase 1)**: Strictly forbids reading `src/`, config, or server logs. Only what a stranger sees (live URL, rendered pages, public `README.md`, clean-room install) is allowed.
  - **Real-Stack Readiness Rule**: Refuses mocked stubs, synthetic fixtures, or frontend-only half-starts. Demands a real full stack (real backend + frontend/Electron CDP/desktop app + real data) — or marks unrun surfaces `Blocked / Not verified`.
  - **Delivers a Brutal 4-Part Stranger Report**: *10-Second Gut Check*, *Chronological Friction Log*, *Exact Abandonment Point*, and *Brutal Verdict Card*. (Phase 2 switches hats to Staff Engineer only if you ask to fix.)

#### Anonymized Case: Catching a "Passing" App That Would Die on Launch Day

| Before `johndoe-audit` | After `johndoe-audit` |
| :--- | :--- |
| Author verified only with preset sample buttons and mocked unit tests (`100% passing`). Thought the landing page and CLI Quickstart were ready for launch. | Cold black-box run typed a real public handle instead of a preset pill and hit fabricated numbers with no "demo" label (`0:22`), saw contradictory scores across two tabs (`0:48`), and found the README `npx` snippet failed outside the repo (`Blocked`). |

**Real Output Slice** (Phase 1 Report Excerpt):

```markdown
1. 10-Second First Impression
   Looks like a developer audit dashboard, though the subheading merely repeats the three cards below it.

2. Chronological Friction & Rage-Quit Log
   - 0:00  Opened preview URL at 390x844 mobile. Header badge pushes the primary CTA off-screen (`scrollWidth > 390`). [Annoyed]
   - 0:22  Entered a real public account instead of clicking the preset chip. Output displays plausible-looking metrics with zero "sample/estimated" warning. [Lost Trust]
   - 0:48  Clicked into the comparison tab — the same account shows two different scores across pages. [Rage-Quit]

3. Exact Abandonment Point
   `0:22` — the moment confident fake numbers appeared on a real query.

4. Brutal Verdict Card
   - Would I Star / Pay / Share on X?: Hard No
   - Top 3 Trust Killers: (1) Fake stats posed as live data, (2) Cross-tab math mismatch, (3) Mobile overflow.
```

- **Try saying**: `"run a John Doe test on localhost:3000"` / `"audit our README from an empty temp dir"` / `"路人审计"` / `"黑盒验收"` / `"全链路实测"`

---

### 4. [`create-pull-request`](./skills/create-pull-request/SKILL.md) — Non-Destructive Rebase, Lockfile Parity & PR Bot Stop-Loss

> **The Pain**: Two things make PRs miserable in the AI era: (1) bloated AI diff recaps that force human reviewers to reverse-engineer intent, and (2) LLM PR bots (like PR Agent) that drip-feed 3 minor comments per push forever — wiping out automated summary blocks if you blindly edit the PR body, or pulling you into an infinite rabbit hole of defensive patches.

- **What It Does**:
  - **Zero-Damage Rebase Preflight**: [`rebase_preflight.sh`](./skills/create-pull-request/scripts/rebase_preflight.sh) dry-runs rebase in an isolated temporary worktree so conflicts are reported with readable commits (never bare SHAs) while your real branch stays untouched.
  - **30-Second Staff-Engineer PR Prose + Review-Debt & Lockfile Guards**: Enforces TL;DR + rationale + tiered verification, checks that non-obvious logic carries intent comments, and verifies lockfile parity (e.g. `pnpm install --frozen-lockfile`) whenever dependencies change.
  - **Fail-Closed PR Agent Preservation**: [`pr_publish.py`](./skills/create-pull-request/scripts/pr_publish.py) supports GitHub, GHE, and Gitea via UTF-8 `--body-file` temp artifacts and aborts rather than overwriting `<!-- pr-agent-generated -->` blocks if boundaries aren't intact.
  - **Tiered `P0 / P1 / P2` Stop-Loss & 2-Round Circuit Breaker**: Batches bot feedback into `P0 Must-Fix`, `P1 Worth-Fixing`, and `P2 Decline`, and forces upstream contract simplification if a bot nitpicks the same heuristic two rounds in a row.

#### Anonymized Case: Stopping a 5-Round PR Bot Drip-Feed Loop

| Before `create-pull-request` | After `create-pull-request` |
| :--- | :--- |
| Every push triggered 3 new defensive nitpicks from the automated PR reviewer; after 4 patches the helper had 6 fallback branches, `package.json` removed a dependency while `pnpm-lock.yaml` stayed stale, and `gh pr edit` wiped the reviewer summary. | Ran `P0/P1/P2` triage: fixed the stale lockfile (`P0`), declined speculative internal null-checks (`P2`), triggered the **2-round circuit breaker** to unify input normalization upstream, and updated via `pr_publish.py` with `preserved_pr_agent: true`. |

**Real Output Slice** (`pr_publish.py --dry-run` JSON + Triage Table):

```json
{
  "platform": "github",
  "action": "update (dry-run)",
  "number": 822,
  "title": "fix(settlement): unify province recovery boundary and sync lockfile",
  "preserved_pr_agent": true
}
```

| Bot Finding | Bucket | Disposition |
| :--- | :--- | :--- |
| Root dependency removed without regenerating `pnpm-lock.yaml` | `P0 — Must Fix` | Regenerated lockfile & verified `pnpm install --frozen-lockfile` |
| Null guard requested on internal typed helper | `P2 — Decline` | Enforced at boundary parser; extra branch adds dead code |
| Round 2 nitpick on half-hour fallback heuristic | `Circuit-Breaker` | Deleted fallback by normalizing time slots upstream |

- **Try saying**: `"create PR"` / `"rebase preflight against main"` / `"triage PR Agent feedback without losing bot blocks"` / `"创建PR"` / `"处理PR Agent反馈"`

---

### 5. [`ship-it`](./skills/ship-it/SKILL.md) — Multi-Worktree Guard, Atomic Commits & CI Merge

> **The Pain**: Running 3 parallel worktrees or coding agents in one repo means `git add -A` will sweep someone else's untracked migration into your PR, dump 40 files into `"wip"`, or push straight onto `main` before linting passes.

- **What It Does**:
  - **Multi-Worktree & Untracked Ownership Guard**: Separates files touched by your task from pre-existing untracked files or edits belonging to sibling worktrees before staging a single line.
  - **Full Delivery Pipeline**: Shared-branch guard -> project quality gates -> explicit-path atomic Conventional Commits (`schema -> backend -> ui -> tests/docs`) -> diff self-review -> authorization gate -> PR via `create-pull-request` -> real CI watch/fix -> merge -> `main` sync + clean worktree/branch tidy-up.

#### Anonymized Case: Splitting Clean Commits Inside a Multi-Agent Repo

| Before `ship-it` | After `ship-it` |
| :--- | :--- |
| Parallel worktree left 4 unrelated untracked infra files in the workspace; running `git add .` bundled schema refactor, UI polish, and stray files into one messy commit on `main`. | Guard isolated the 4 foreign files untouched, spun up `feat/custom-dashboard-presets`, passed `lint`/`typecheck`/`vitest`, sliced 3 atomic commits, watched CI green, and cleaned up the merged worktree. |

**Real Output Slice** (`git log --oneline` after Step 3):

```text
9c41e0b test(dashboard): cover preset drag-drop persistence and empty fallback
3f82a19 feat(dashboard): add out-of-the-box presets and AI template builder entry
1d09b44 feat(schema): define typed dashboard widget registry and layout contract
```

- **Try saying**: `"ship it"` / `"commit in clean atomic batches"` / `"clean up merged branches and worktrees"` / `"收尾"` / `"分批次提交"` / `"开PR跑CI合并"`

---

## 4 Copy-Paste Workflow Playbooks

### Playbook 1: Cross-Agent Rescue (Another Agent Wrote a Questionable Fix)

```text
Use $another-guy Mode C to pick up the last Codex session on this repo.
Treat its summary and tests as unverified hypotheses: verify against real code and runtime,
give me a Keep / Patch / Rebuild verdict, and once confirmed finish with $create-pull-request.
```

### Playbook 2: Ship-Ready UI & Stranger Gauntlet

```text
Polish this page with $polish-my-product (run dom-ruler-audit.js across desktop + 390px mobile
and light/dark modes). Once clean, switch hats to $johndoe-audit Phase 1 with zero source reading
on the live running stack — tell me the exact second a stranger would quit.
```

### Playbook 3: Breaking Infinite PR-Bot Drip-Feed Loops

```text
Use $create-pull-request Step 5 to batch-triage all PR Agent comments into P0 / P1 / P2.
Do not patch speculative P2 nitpicks; apply the 2-round circuit breaker if needed,
update the PR safely via pr_publish.py preserving PR Agent sections, and show the disposition table.
```

### Playbook 4: Power Stack (`mattpocock/skills` + `poteto/pstack` + `T4HD3R/skills`)

1. `/grill-me` + `/tdd` *(mattpocock)* or `/poteto-mode` + `/hunt` *(pstack)* -> nail requirements, architecture, and core implementation.
2. `another-guy` -> hand off cleanly across models or audit another agent's branch.
3. `polish-my-product` + `johndoe-audit` -> prove pixels, copy honesty, and cold stranger trust on the live stack.
4. `ship-it` + `create-pull-request` -> slice clean commits, preflight rebase, tame PR bots, watch CI, merge, and tidy worktrees.

---

## Quick Reference Catalog

| Skill | Category | Core Role | Bundled Helpers |
| :--- | :--- | :--- | :--- |
| [`another-guy`](./skills/another-guy/SKILL.md) | Relay & Takeover | Zero-pollution `.git/another-guy/latest.md` relay + `.jsonl` / `.jsonl.zst` session extraction + Mode C skeptical takeover | `read_session.py`, `relay-schema.md` |
| [`polish-my-product`](./skills/polish-my-product/SKILL.md) | Product Craft | Apple HIG hierarchy, vertical icon axes, concentric radii, honest copy, full state machines & DOM pixel ruler | `dom-ruler-audit.js`, `craft-rubric.md`, `optical-alignment.md` |
| [`johndoe-audit`](./skills/johndoe-audit/SKILL.md) | Black-Box QA | 90-second stranger audit with Zero-Code Firewall & Real-Stack Readiness across Web, CLI, Desktop & Electron CDP | `persona-checklists.md` |
| [`create-pull-request`](./skills/create-pull-request/SKILL.md) | Delivery & Git | Isolated worktree rebase preflight, 30s PR prose, lockfile parity, fail-closed PR Agent guard & P0/P1/P2 triage | `rebase_preflight.sh`, `pr_check.py`, `pr_publish.py`, `pr-template.md` |
| [`ship-it`](./skills/ship-it/SKILL.md) | Delivery & Git | Multi-worktree ownership guard, quality gates, atomic commits, CI watch/fix, merge & worktree cleanup | — *(delegates PR step to `create-pull-request`)* |

---

## Local Validation & Testing

Zero third-party dependencies (Python 3.9+ and Node.js 18+ for JS syntax check):

```bash
python3 -B scripts/validate_repo.py
python3 -B -m unittest discover -s tests -v
node --check skills/polish-my-product/scripts/dom-ruler-audit.js
bash -n skills/create-pull-request/scripts/rebase_preflight.sh
```

`validate_repo.py` automatically verifies Agent Skills spec compliance, 6-manifest parity (Codex, Claude Code, Antigravity, `skills.sh`), pure LF endings, zero tracked bytecode, valid relative links, and zero leaked personal paths or secret literals.

Contributions welcome — see [CONTRIBUTING.md](./CONTRIBUTING.md) and [AGENTS.md](./AGENTS.md).

## License

[MIT](./LICENSE)
