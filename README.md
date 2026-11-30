# T4HD3R Agent Skills

[English](./README.md) | [简体中文](./README.zh-CN.md)

Battle-tested, harness-agnostic Agent Skills for shipping real production software — from cross-agent handoff and optical UI polish to zero-code stranger audits and disciplined PR delivery.

Compatible with **Claude Code**, **OpenAI Codex CLI**, **Antigravity**, **Cursor**, **OpenCode**, **Gemini CLI**, and any agent supporting the [Agent Skills specification](https://agentskills.io).

---

## Quick Install

### Option 1: `npx skills` (Recommended — Works Across Most Agents)

Install the entire suite:

```bash
npx skills add T4HD3R/skills
```

Or install individual skills:

```bash
npx skills add T4HD3R/skills --skill another-guy
npx skills add T4HD3R/skills --skill polish-my-product
npx skills add T4HD3R/skills --skill johndoe-audit
npx skills add T4HD3R/skills --skill create-pull-request
npx skills add T4HD3R/skills --skill ship-it
```

### Option 2: Claude Code Plugin Marketplace

```text
/plugin marketplace add T4HD3R/skills
```

### Option 3: Antigravity Plugin

Add or install directly from `https://github.com/T4HD3R/skills` (detected via root [`plugin.json`](./plugin.json) and `skills/`).

### Option 4: Manual Install

```bash
git clone https://github.com/T4HD3R/skills.git
cp -R skills/skills/* ~/.agents/skills/
```

---

## How the 5 Skills Fit Together

```mermaid
flowchart LR
    AG["another-guy<br/>Cross-Harness Relay"] --> DEV["Build & Iterate"]
    DEV --> PMP["polish-my-product<br/>Optical UI/UX Craft"]
    PMP --> JDA["johndoe-audit<br/>Zero-Code User Audit"]
    JDA -->|UX / trust friction| DEV
    JDA -->|Passes cold test| SI["ship-it<br/>Atomic Commits -> Gates -> CI -> Merge"]
    SI -->|PR & rebase stage| CPR["create-pull-request<br/>Preflight + High-Signal PR"]
    SI -->|Session handoff| AG
```

Every skill is **100% standalone** and collaborates cleanly when installed together.

---

## Skills Catalog

| Skill | Category | What It Does | Bundled Helpers | Example Triggers |
| :--- | :--- | :--- | :--- | :--- |
| [`another-guy`](./skills/another-guy/SKILL.md) | Workflow & Relay | Cross-harness handoff (`latest.md` under `.git/another-guy/`) + direct secret-redacted transcript extraction from Claude Code, Codex CLI, and Antigravity. | `read_session.py`, `relay-schema.md` | `"another guy"`, `"hand off to Codex"`, `"pick up last Claude session"`, `"交棒"`, `"接棒"` |
| [`polish-my-product`](./skills/polish-my-product/SKILL.md) | Product Craft | Apple HIG + Impeccable-grade UI polish: structure before paint, ruler alignment, vertical icon center axes, concentric radii, full state machines, anti-AI-slop. | `dom-ruler-audit.js`, `craft-rubric.md`, `optical-alignment.md` | `"polish my product"`, `"check icon alignment"`, `"去AI味"`, `"光学对齐"` |
| [`johndoe-audit`](./skills/johndoe-audit/SKILL.md) | Quality & QA | Zero-code black-box audit as a skeptical stranger from X/HN/GitHub with 90s patience; tests live flows, README onboarding, package squating, and real external repos. | `persona-checklists.md` | `"John Doe test"`, `"passerby audit"`, `"路人审计"`, `"黑盒验收"` |
| [`create-pull-request`](./skills/create-pull-request/SKILL.md) | Delivery & Git | Non-destructive worktree rebase preflight, repo-language 30-second PR prose, fail-closed PR Agent block preservation, GitHub/GHE/Gitea publishing, and rational bot triage. | `rebase_preflight.sh`, `pr_check.py`, `pr_publish.py`, `pr-template.md` | `"create PR"`, `"rebase preflight"`, `"triage PR Agent"`, `"创建PR"` |
| [`ship-it`](./skills/ship-it/SKILL.md) | Delivery & Git | End-to-end delivery orchestrator: branch guard -> local gates -> logical atomic Conventional Commits -> diff self-review -> PR -> CI watch/fix -> merge -> main sync. | — *(delegates PR step to `create-pull-request` when present)* | `"ship it"`, `"commit in batches and open PR"`, `"收尾"`, `"开PR跑CI合并"` |

---

## Design Highlights

- **Zero personal or internal coupling**: All helper scripts use Python 3.9+ standard library only (`--body-file` UTF-8 temp files for Windows CLI safety, `tempfile.gettempdir()`, pure LF line endings).
- **`another-guy` leaves `git status` untouched**: Relay packets live inside `<git-common-dir>/another-guy/latest.md` so worktrees and multiple harnesses share state without dirtying repositories.
- **`polish-my-product` measures real pixels**: Inject [`dom-ruler-audit.js`](./skills/polish-my-product/scripts/dom-ruler-audit.js) into Playwright, Chrome DevTools MCP, or any browser console to flag `> 1px` vertical icon axis drift, `1–6px` edge near-misses, non-concentric radii, missing placeholders, and horizontal overflow.
- **`johndoe-audit` enforces a strict Zero-Code Firewall**: Phase 1 forbids reading `src/` or stack traces so findings reflect raw stranger friction and trust killers instead of engineer excuses.
- **`create-pull-request` protects automated reviewers fail-closed**: Updating an open PR fetches the live body and aborts if PR Agent section boundaries cannot be safely located.

---

## Local Validation & Testing

Zero external dependencies required (Python 3.9+ and Node.js 18+ for syntax check):

```bash
python -B scripts/validate_repo.py
python -B -m unittest discover -s tests -v
node --check skills/polish-my-product/scripts/dom-ruler-audit.js
```

Contributions welcome — see [CONTRIBUTING.md](./CONTRIBUTING.md) and [AGENTS.md](./AGENTS.md).

## License

[MIT](./LICENSE)
