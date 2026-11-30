---
name: polish-my-product
description: >-
  Elevate real production web and app interfaces to Apple HIG and
  Impeccable-grade craft with ruler-level geometric and optical alignment,
  honest human product copy, complete state machines, coherent
  micro-interactions, and browser-measured DOM verification. Use when
  polishing, redesigning, or auditing production UI/UX ("去AI味", "AI Slop",
  "精细打磨", "UI重构", "尺子对齐", "光学对齐", "组件一致性",
  "文案优化", "polish my product").
license: MIT
compatibility: >-
  Works in any Agent Skills harness; DOM ruler script runs in Playwright, Chrome DevTools MCP, Puppeteer, or browser console.
metadata:
  author: T4HD3R
  version: "1.1.0"
---

# Polish My Product

Bring production interfaces up to uncompromising craft: coherent information architecture, ruler-grade geometric and optical alignment, complete state machines, Apple HIG clarity and restraint, and browser-measured visual proof.

Detailed references live in `<skill-dir>/references/craft-rubric.md` and `<skill-dir>/references/optical-alignment.md`.

## Companion Skill Orchestration (Standalone-Ready)

This skill works 100% standalone via `<skill-dir>/references/` and `<skill-dir>/scripts/dom-ruler-audit.js`. When companion UI skills are installed in the active harness, collaborate by responsibility rather than duplicating effort:
- Granular CSS/token recipes -> `better-ui`, `better-layout`, `better-typography`, `better-colors`, `better-accessibility`, `better-writing`
- Motion tokens & timing tuning -> `transitions-dev`, `transitions-polish`
- Isolated state or hostile-data workbenches -> `state-machine`, `break`, `variant`
- Aesthetic direction -> `ui`, `impeccable`

---

## Five Production Craft Pillars

### 1. Structure Before Paint (Zero-Reskin Rule)
- **Classify Surface Mode first**:
  - *High-Ambition Brand / Marketing*: expressive hero, distinct visual point of view, generous whitespace, deliberate typography.
  - *High-Precision Functional / Tool*: dense clarity, calm neutral surfaces, crisp hierarchy, zero decorative distraction.
- **Read project context**: Honor existing `DESIGN.md`, `PRODUCT.md`, and theme tokens if present.
- **Anti-Broken-Window Rule**: Respect real repository architecture contracts, but never let sloppy legacy screens or dated copy lower the structural and visual bar of new or refactored interfaces.
- **Audit the skeleton before styling**: Swapping a component library or accent color on top of a cluttered or weak page layout is a failure. Fix grouping, reading order, visual weight, and information density first.

### 2. Ruler-Level Geometric & Optical Rigor
See `<skill-dir>/references/optical-alignment.md` for exact recipes:
- **Shared Alignment Rails**: Page headers, toolbars, sidebars, section headings, card titles, and form rows must snap to a minimal set of shared leading/trailing edges. Eliminate accidental 1–6px edge drift.
- **Vertical Icon Center Axis**: Vertically stacked leading icons in navigation rails, menus, dropdowns, and settings lists must sit inside identical fixed icon slots (`w-5 h-5 flex items-center justify-center shrink-0`) so `iconCenterX` aligns within `<= 0.5–1px` regardless of icon aspect ratio. Match icon stroke weight to adjacent text weight (`1.5px@400` to `2px+@600–700`).
- **Optical Over Mathematical Centering**:
  - Buttons with text + icon: give the icon side ~`2px` less inline padding.
  - Directional/asymmetric triangles (`play`, `send`, `caret`): shift ~`1–2px` toward the tip.
  - Nested rounded surfaces: enforce concentric radii `R_outer = R_inner + padding + borderWidth` (up to `24px` padding).
  - Numeric metrics, tables, prices, timestamps: enforce `font-variant-numeric: tabular-nums`.

### 3. Apple HIG Clarity, Deference, Depth & Spatial Continuity
See `<skill-dir>/references/craft-rubric.md` for the full Anti-AI-Slop rubric:
- **Clarity, Honesty & Scannability**:
  - Replace leaked engineering/schema jargon and raw IANA city timezones with human product language (e.g., *"Metric Definitions"* over internal schema jargon; *"Beijing Time"* / *"PT"* over raw IANA city labels like *"Shanghai Time"*).
  - Honestly distinguish **missing data**, **stale/cached data**, and the **real error cause** — never blur them into vague *"not up to date"* banners or mislabel non-network failures as *"network issue"*.
  - Delete self-explanatory helper instructions (*"Click tabs below..."*) and headings that merely paraphrase cards right beneath them; never dump multi-sentence guides as a flat wall of muted secondary text (group cleanly and highlight key facts with primary weight/color).
  - Never display fabricated mock numbers as live truth; repeated metrics across pages must read from one timestamped source.
- **Deference (Less Is More)**: Strip decorative uppercase micro-eyebrows above section titles; minimize 1px structural dividers (separate groups with spacing, surface contrast, or soft fade transitions); remove redundant controls (e.g., an `X` close button when Accept/Reject buttons already exist); prefer crisp static icons over cheap animated SVGs.
- **Depth & Motion**:
  - Drive interactive state with interruptible CSS transitions or zero-bounce springs (never rigid keyframes).
  - Keep high-frequency actions (`hover`, `tab`, typing) <= `150ms` or instant; keep exits shorter/smaller than enters.
  - **Zero Height Jump**: Interactive tabs, mode switchers, and hero previews must maintain a stable height across state switches.
  - Guard all motion with `prefers-reduced-motion` and always pair animation with a static cue (color, icon, or label).

### 4. Complete Production State Machine & Ergonomics
Verify every interactive surface across all reachable states:
- `default`, `hover` (strictly inside `@media (hover: hover)`), `active/pressed` (`0.96` scale only on enabled interactive triggers), `focus-visible`, `loading/skeleton`, `empty` (actionable), `error` (clear recovery path), `disabled`, `long-text / i18n growth`, and `mobile`.
- **Forms & CRUD**: Give every text input a meaningful `placeholder`. Pick `Dialog` vs `Sheet` by workflow weight; demote or remove optional fields to cut cognitive load.
- **Global Chrome**: Keep secondary utilities (language switcher, theme toggle) compactly organized (e.g., inside utility/user menus) instead of cluttering primary navigation.
- **System Compliance**: Strictly use the repository's declared component & chart libraries; never hand-roll shadow primitives (`.panel`, custom modals/tabs).

### 5. Mandatory Live Browser Proof ("Electronic Ruler" + Multi-Viewport)
Never sign off from source code alone when a preview or live URL can run:
1. Evaluate `<skill-dir>/scripts/dom-ruler-audit.js` inside your active browser tool (`Playwright`, `Chrome DevTools MCP`, `ego-browser`, `Puppeteer`, or console) on the rendered page.
2. Inspect the returned metrics: horizontal overflow, vertical icon center-axis delta (`> 1px`), leading-edge near-misses (`1–6px`), non-concentric nested radii, missing placeholders, missing `overscroll-behavior: contain` on scrollable overlays, and tab-switch height stability.
3. Review real screenshots across **4 viewports** (`1440x900`, `1100x760`, `820x760`, `390x844`) and **light/dark modes** (plus active locales). Fix visual flaws before delivering.
4. Report every surface you actually verified and honestly mark anything unrun as `Not verified`.
