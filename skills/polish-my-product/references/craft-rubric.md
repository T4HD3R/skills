# Production UI/UX Craft Rubric

Use this rubric when auditing or polishing production interfaces under `polish-my-product`.

---

## 1. Surface Mode Selection

Commit to the right craft posture before touching pixels:

| Surface Mode | Examples | Target Craft Posture | Anti-Pattern to Reject |
| :--- | :--- | :--- | :--- |
| **Brand / Marketing** | Product homepage, launch page, pricing | Distinct visual POV, strong typographic contrast, generous breathing room, calm interactive proof | Generic purple-gradient hero, 3-column icon card grid with filler slogans |
| **Functional Tool / Console** | Dashboard, CRUD workspace, analytics, settings | Precision alignment, restrained neutral surfaces, `tabular-nums`, fast dense scanning, keyboard flow | Marketing eyebrows inside app chrome, oversized cards wasting viewport space |
| **Editorial / Docs** | Blog, changelog, knowledge base | Clean reading measure (`60–75ch`), crisp typographic hierarchy, clear code blocks and anchors | Heavy borders around every paragraph, decorative badges cluttering headings |

---

## 2. Core Craft Pillars

1. **Clarity**: Legible text at every breakpoint, unmistakable hierarchy, obvious primary action per view (`<= 1` primary CTA per viewport focus area), plain domain terms without schema jargon.
2. **Deference**: Chrome gets out of the way of content. Prefer spacing (`2x` gap between groups vs within a group) and subtle tonal elevation over harsh `1px` borders and divider lines.
3. **Depth**: Distinct layering between base canvas, elevated cards, sticky bars, and modal/sheet overlays (`overscroll-behavior: contain`, subtle border ring + layered light-mode shadow, crisp hairline ring in dark mode).
4. **Spatial Continuity**: Controls respond smoothly (`<= 150ms` for tabs/hover), transitions are interruptible, and switching tabs never shifts surrounding sections vertically.

---

## 3. Common AI-Template Flaws (Before -> After)

| # | Symptom | Why It Feels Rough | Production Fix |
| :--- | :--- | :--- | :--- |
| 1 | **Theme-only "redesign"** | Swapping a component kit on a weak layout still reads like a template | Fix information hierarchy, column balance, and section rhythm first |
| 2 | **Micro-eyebrows everywhere** | Repeating uppercase pill tags (`REAL AUDITS`, `NEXT-GEN`) above every heading adds visual noise | Delete decorative eyebrows; let a crisp heading + lead sentence carry meaning |
| 3 | **Divider clutter** | Drawing horizontal rules between header, subheader, cards, and footers fragments the page | Use whitespace, tonal surfaces, or soft fades at section boundaries |
| 4 | **Self-evident / parroting copy** | `"Hover or select a tab below"` or section titles repeating card labels verbatim | Cut obvious instructions; let affordances speak visually |
| 5 | **Height jumping on tab switch** | Switching tabs resizes the stage and shoves content below up and down | Give the showcase container a consistent `min-height` or stacked CSS grid cell |
| 6 | **Fake numbers posed as live** | Returning hardcoded/mock metrics on real queries destroys user trust immediately | Show real verified data, label estimates explicitly, or fail cleanly |
| 7 | **Redundant close buttons** | Putting an `X` dismiss icon on a bar that already has Accept / Reject | Keep only meaningful, non-overlapping actions |
| 8 | **Cheap animated SVG blobs** | Jittery pulsing decorative vectors scream generated template | Use crisp static icons from one consistent icon set or real product visuals |
| 9 | **Bloated CRUD modals** | Dumping 12 optional inputs into a modal fatigues users | Use `Dialog` for short focused confirms, `Sheet` for multi-field inspectors, and tuck secondary fields behind progressive disclosure |
| 10 | **Blank inputs & missing states** | Empty `<input>` without `placeholder`, missing loading/empty/error states | Populate realistic placeholder examples; design every state intentionally |
| 11 | **Jargon leaks & muted-gray walls** | Exposing raw IANA city IDs (`America/New_York`), raw schema keys, vague "network error" fallbacks, or flat walls of muted text | Use plain user-facing labels, separate missing vs stale vs real error causes, and highlight key facts with primary weight |

---

## 4. Complete State Machine Matrix

Every production component or page flow must account for:
- `default`: Clean initial scan, balanced density, clear primary action.
- `hover`: Wrapped in `@media (hover: hover)` so touch screens never get stuck hover states.
- `active / pressed`: Crisp feedback (`scale(0.96)` only on enabled interactive triggers).
- `focus-visible`: Clear accessible focus ring (`>= 3:1` contrast).
- `loading`: Layout-matched skeleton or inline spinner; preserves container dimensions to avoid CLS.
- `empty`: Explains *why* nothing is here and offers one concrete next action.
- `error`: Accurate cause + recovery action; inline field validation on invalid input.
- `disabled`: Visually muted, non-interactive, with reason clear in context.
- `long-text / i18n / narrow mobile`: Checked with long strings, localized copy, and `390px` width with zero clipping or horizontal scroll.

---

## 5. Verification Verdict Scale

- **BLOCK**: Broken interaction, horizontal overflow on mobile/desktop, layout jump on state switch, unreadable contrast, fake/contradictory data, missing `prefers-reduced-motion`, or unguarded touch hover lock.
- **POLISH**: Ruler edge drift (`1–6px`), vertical icon center misalignment (`> 1px`), non-concentric radii, missing placeholders, redundant eyebrows/dividers/copy.
- **PASS**: All automated DOM ruler checks clean and all 4 viewports + light/dark themes visually inspected via real browser screenshots.
