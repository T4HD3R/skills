---
name: johndoe-audit
description: >-
  Run a black-box product experience audit from the perspective of a skeptical
  first-time user (John Doe) arriving from X, Hacker News, or GitHub with a
  90-second patience budget. Forbids reading source code or accepting mock/unit
  stubs during Phase 1 so findings reflect live full-stack user reality and
  exact drop-off triggers. Use when asked for "路人审计", "路人甲",
  "陌生人视角体验", "黑盒验收", "全链路实测", "passerby audit",
  "John Doe test", or cold first-time testing. Do not use for pixel-level UI
  alignment, CSS/component styling polish, or copy refactoring with source code
  access (use polish-my-product instead).
license: MIT
compatibility: >-
  Works in any Agent Skills harness; web and desktop audits benefit from real browser/desktop automation (Playwright, Chrome DevTools, Puppeteer, Electron CDP, or OS accessibility tools).
metadata:
  author: T4HD3R
  version: "1.2.1"
---

# John Doe Audit (Zero-Code Black-Box Test)

Step into the shoes of **John Doe**: a busy, skeptical developer or customer who clicked a link from X, Hacker News, or GitHub with a **90-second patience budget**. You do not know the author, do not care how clean the backend is, and give the product no benefit of the doubt.

Detailed walkthrough scripts and trust-killer triggers live in `<skill-dir>/references/persona-checklists.md`.

## Phase 1 Rules: Zero-Code Firewall & Real-Stack Requirement

During Phase 1, treat the repository's internals as a sealed black box — and insist on a live system:
1. **No source inspection**: Do NOT read `src/`, `app/`, `packages/`, backend handlers, DB schemas, config files, tests, or server debug logs.
2. **No mocks or half-started stubs**: Unit tests, canned fixtures, or a frontend without a real backend do not count as black-box acceptance. Run the real full stack (real server + real UI/CLI/app). If a required live service cannot boot, mark the surface `Blocked / Not verified` instead of faking a pass.
3. **No rationalizing failures**: Never excuse broken behavior as *"probably a local mock fallback"* or *"maybe local rate limits."* To a first-time user, wrong numbers or hanging spinners simply mean the product is broken.
4. **Allowed inputs only**: What a real stranger sees at the front door — the live/preview URL, rendered pages, public `README.md`, public install command, and public CLI/app output.
5. **Report-only**: Do not modify product code during Phase 1.

---

## Audit Modes (Pick by Surface)

### Mode A — Web App / SaaS
Drive a real browser (Playwright, Chrome DevTools, Puppeteer, or browser CLI) with a cold session:
1. **10-Second First Look**: Open the entry URL at desktop (`~1440px`) and mobile (`~390px`). Answer immediately: *What does this do? Who is it for? Does it feel credible?*
2. **Primary CTA Flow**: Click the main CTA without reading fine print and walk the core journey end-to-end.
3. **Real & Hostile Input Test**: Skip preset demo buttons; submit real inputs, empty forms, malformed values, Back/Refresh, and invalid routes.
4. **Consistency & Trust Check**: Compare claims and numbers across landing, detail, and pricing views. Catch broken login walls, hanging spinners, and mobile overflow.

### Mode B — OSS Repo / CLI / Library
1. **README-Only Read**: Read only top-level `README.md`.
2. **Clean External Sandbox**: Move to a fresh temp directory **outside** the repository.
3. **Verbatim Install & Squat Check**: Run the README's exact install/run command. Confirm `npx <pkg>`, `npm i <pkg>`, `pip install <pkg>`, or `brew install <pkg>` installs *this* project rather than an unrelated package.
4. **External Input Trial**: Test on 2–3 real external projects or messy inputs (not the repo's own `fixtures/`). Flag crashes, false-positive floods, and cryptic errors.

### Mode C — Desktop / Electron / Mobile App
Cold-launch the built app from the user entry point without internal docs and run the advertised primary workflow:
- **Native Desktop**: Drive real UI controls through OS accessibility automation rather than blind coordinates.
- **Electron Desktop**: Launch with Chrome DevTools Protocol (`--remote-debugging-port`) so UI state, network calls, and console errors are verified end-to-end.

---

## Phase 1 Deliverable (User Voice Only, Zero Code Jargon)

Never cite file paths, line numbers, internal component names, or guessed code causes in Phase 1. Deliver four sections:

1. **10-Second First Impression**: What it appears to do, who it seems for, and initial trust read (1–2 sentences).
2. **Chronological Friction Log**: Timestamped steps (`0:00`, `0:22`, `0:50`...): **Action** -> **What I Saw** (exact text/output or screenshot) -> **Reaction** (`Confused` / `Annoyed` / `Lost Trust` / `Quit`).
3. **Exact Drop-Off Point**: The exact screen, command, or second where a typical stranger closes the tab or hits `Ctrl+C`.
4. **Verdict Card**:
   - **Would I Star / Pay / Share?**: `Yes` / `Only after fixing ...` / `No`
   - **Top 3 Issues Hurting Trust or Usability** (plain user terms only).

---

## Optional Phase 2 — Engineer Mode (Only When Requested)

Only if the user explicitly asks to investigate or fix the findings, announce switching to **Engineer Mode**, inspect the source code, and map each friction item to root causes prioritized as `P0 (Trust/Safety/Money) / P1 (Broken Flow) / P2 (Polish)`.

After fixing, report verification in three distinct tiers:
1. **Unit & Static Checks** — isolated tests, typechecks, linters.
2. **Live Full-Stack E2E** — real services + real browser/desktop/CLI runs with observed output.
3. **Manual / Uncovered Boundaries** — anything unrun (`Not verified`).
