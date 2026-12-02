---
name: polish-my-product
description: >-
  Audit and polish real production web and app interfaces with ruler-level
  geometric and optical alignment, plain human product copy, complete UI state
  machines, calm micro-interactions, and browser-measured DOM verification.
  Use when polishing, redesigning, or auditing visual UI/UX craft and fixing
  layout, spacing, copy, or component styling ("去AI味", "AI Slop", "精细打磨",
  "UI重构", "尺子对齐", "光学对齐", "组件一致性", "文案优化", "polish my product").
  Do not use for a zero-code, first-time stranger black-box product experience
  test without inspecting source code (use johndoe-audit instead).
license: MIT
compatibility: >-
  Works in any Agent Skills harness; the bundled DOM ruler script runs in Playwright, Chrome DevTools, Puppeteer, or browser console.
metadata:
  author: T4HD3R
  version: "1.3.1"
---

# Polish My Product

Raise a working UI from "template draft" to production craft: clear hierarchy, ruler-verified alignment, honest plain-language copy, complete interactive states, and real browser verification.

Detailed checklists and CSS recipes live in `$SKILL_DIR/references/craft-rubric.md` and `$SKILL_DIR/references/optical-alignment.md`.

## Companion Skills (Optional)

This skill works standalone via `$SKILL_DIR/references/` and `$SKILL_DIR/scripts/dom-ruler-audit.js`. If specialized UI/accessibility/motion skills are also installed, defer granular token or animation recipes to them instead of duplicating work.

---

## Five Production Craft Pillars

### 1. Structure Before Paint
- **Pick the surface posture first**:
  - *Marketing / Landing*: clear visual point of view, generous whitespace, deliberate typography.
  - *Functional Tool / Console*: calm neutral surfaces, compact scannable hierarchy, zero decorative clutter.
- Honor existing `DESIGN.md`, `PRODUCT.md`, and theme tokens if present.
- **No Broken Windows**: Respect real repository architecture contracts, but do not let dated legacy screens drag down the visual or structural bar of new or refactored views.
- Fix grouping, reading order, visual weight, and information density before touching colors or borders.

### 2. Geometric & Optical Rigor
See `$SKILL_DIR/references/optical-alignment.md` for exact CSS patterns:
- **Shared Alignment Rails**: Snap page headers, toolbars, section headings, cards, and form labels to a minimal set of vertical rails. Eliminate 1–6px accidental edge drift.
- **Vertical Icon Center Axis**: Wrap vertically stacked leading icons in identical fixed square slots (`w-5 h-5 flex items-center justify-center shrink-0`) so `iconCenterX` aligns within `<= 1px` regardless of SVG aspect ratio. Match icon stroke weight to adjacent text weight (`1.5px@400` to `2px+@600–700`).
- **Optical Adjustments**:
  - Text + icon buttons: give the icon side ~`2px` less inline padding.
  - Directional triangles (`play`, `send`, `caret`): nudge ~`1–2px` toward the tip.
  - Nested rounded containers: use concentric radii `R_outer = R_inner + padding + borderWidth` (for inset padding up to `24px`).
  - Metrics, tables, prices, timestamps: enforce `font-variant-numeric: tabular-nums`.

### 3. Clarity, Deference & Calm Motion
See `$SKILL_DIR/references/craft-rubric.md` for the full Anti-AI-Slop checklist:
- **Plain, Honest Product Copy**:
  - Replace leaked schema names, raw enum keys, and raw IANA timezone strings (like `America/New_York`) with natural user-facing labels.
  - Distinguish **empty/missing data**, **stale cached data**, and the **real error cause** — never blur them into vague status banners or mislabel validation/server errors as "network errors".
  - Cut self-explanatory filler (*"Click tabs below..."*) and headings that parrot cards right beneath them; break long explanations into scannable groups with primary-weight key points instead of flat muted-gray walls.
  - Never show fabricated mock numbers as live metrics; repeated stats across views must read from one source.
- **Deference**: Strip decorative uppercase micro-eyebrows above headings; replace excess `1px` structural dividers with spacing or tonal contrast; remove redundant controls (e.g., an `X` close icon beside explicit Accept/Reject buttons).
- **Motion & Height Stability**: Keep hover/tab transitions `<= 150ms` and interruptible; lock interactive tab/switcher containers to **zero vertical height jump** across states; guard motion with `prefers-reduced-motion`.

### 4. Complete UI State Machine
Verify every interactive flow across: `default`, `hover` (inside `@media (hover: hover)`), `active/pressed`, `focus-visible`, `loading/skeleton`, `empty` (with next action), `error` (clear cause + recovery), `disabled`, long/localized text, and mobile (`390px`).
- Give every visible text input a realistic `placeholder`.
- Use the repository's declared component and chart libraries rather than hand-rolling shadow primitives.

### 5. Live Browser Measurement ("DOM Ruler")
Never sign off from source code alone when a preview can run:
1. Evaluate `$SKILL_DIR/scripts/dom-ruler-audit.js` in Playwright, Chrome DevTools, Puppeteer, or the browser console.
2. Fix reported horizontal overflows, vertical icon axis drift (`> 1px`), leading-edge near-misses (`1–6px`), non-concentric nested radii, missing placeholders, missing `overscroll-behavior: contain`, and nested interactive elements. If `pass` is false and `overflowingElements` is empty, read `overflowReason` first: the document can be wider than the viewport even when no element border box crosses the edge. Child boxes dragged along by an overflowing parent are left out of the list.
3. Visually check real screenshots across **4 viewports** (`1440x900`, `1100x760`, `820x760`, `390x844`) and light/dark modes.
4. Report only what was actually verified and label unrun checks `Not verified`.
