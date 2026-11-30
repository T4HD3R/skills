# Production UI/UX Craft Rubric (Apple HIG + Impeccable + Anti-AI-Slop)

Use this rubric when auditing or redesigning production interfaces under `polish-my-product`.

---

## 1. Surface Mode Selection

Commit to the right craft posture before touching pixels:

| Surface Mode | Examples | Target Craft Posture | Anti-Pattern to Reject |
| :--- | :--- | :--- | :--- |
| **Brand / Marketing** | Product homepage, launch page, pricing | Distinct visual POV, strong typographic contrast, generous breathing room, calm interactive proof | Generic purple-gradient hero, 3-column icon card grid with filler slogans |
| **Functional Tool / Console** | Dashboard, CRUD workspace, analytics, settings | Precision alignment, restrained neutral surfaces, `tabular-nums`, fast dense scanning, keyboard flow | Marketing eyebrows inside app chrome, oversized cards wasting viewport space |
| **Editorial / Docs** | Blog, changelog, knowledge base | Clean reading measure (`60–75ch`), crisp typographic hierarchy, clear code blocks and anchors | Heavy borders around every paragraph, decorative badges cluttering headings |

---

## 2. Apple HIG Four-Pillar Checklist

1. **Clarity**: Legible text at every breakpoint, unmistakable hierarchy, obvious primary action per view (`<= 1` primary CTA per viewport focus area), precise domain terminology without jargon.
2. **Deference**: UI chrome gets out of the way of content. Prefer spacing (`2x` gap between groups vs within a group) and subtle tonal elevation over harsh `1px` borders and divider lines.
3. **Depth**: Distinct layering between base canvas, elevated cards, sticky bars, and modal/sheet overlays (`overscroll-behavior: contain`, subtle border ring + layered light-mode shadow, crisp hairline ring in dark mode).
4. **Direct Manipulation & Spatial Continuity**: Controls respond smoothly (`<= 150ms` for tabs/hover), transitions are interruptible, and switching views/tabs never teleports surrounding sections vertically.

---

## 3. Top 10 AI-Slop Kills (Before -> After)

| # | AI-Slop Symptom | Why It Fails Production Standards | Production Fix |
| :--- | :--- | :--- | :--- |
| 1 | **Theme-only "redesign"** | Swapping component lib/accent color while keeping weak page skeleton still feels 60/100 | Restructure information hierarchy, column balance, and section rhythm first |
| 2 | **Micro-eyebrows everywhere** | Repeating uppercase pill tags (`REAL AUDITS`, `NEXT-GEN`) above every heading adds visual noise | Delete decorative eyebrows; let crisp heading + clear lead sentence carry meaning |
| 3 | **Divider clutter** | Drawing horizontal rules between header, subheader, cards, and footers fragments the page | Use whitespace, tonal surfaces, or soft gradient fades at section boundaries |
| 4 | **Self-evident / parroting copy** | `"Hover or select a pillar to inspect"` or section titles repeating the exact card labels below | Cut obvious instructions; let affordances speak visually |
| 5 | **Hero height jumping on tab switch** | Switching tabs resizes the hero card and shoves the page below up and down | Give the showcase container a consistent `min-height` or matched aspect box |
| 6 | **Fake numbers posed as real** | Returning hardcoded/mock metrics on real queries destroys user trust instantly | Show real verified data, label estimates explicitly, or fail cleanly |
| 7 | **Redundant close buttons** | Putting an `X` dismiss button on a bar that already has Accept / Reject | Keep only meaningful, non-overlapping actions |
| 8 | **Cheap animated SVG illustrations** | Jittery pulsing blobs or synthetic vector drawings scream template | Use crisp static icons from one consistent icon set or real product previews |
| 9 | **Bloated CRUD modals** | Dumping 12 optional config inputs into a modal fatigues users | Use `Dialog` for short focused confirms/creates, `Sheet` for multi-field inspectors, and demote secondary fields behind progressive disclosure |
| 10 | **Blank inputs & half-baked states** | Empty `<input>` without `placeholder`, missing loading/empty/error states | Populate every input with realistic placeholder examples; design every state intentionally |
| 11 | **Jargon leaks & muted-gray walls** | Exposing raw IANA labels (*"Shanghai Time"*), internal terms, vague *"not latest"* / *"network error"* fallbacks, or flat paragraphs of low-contrast text | Use human terms (*"Beijing Time"*, *"Metric Definitions"*), distinguish missing vs stale vs real error causes, and highlight key facts with crisp hierarchy |

---

## 4. Complete State Machine Matrix

Every production component or page flow must account for:
- `default`: Clean initial scan, balanced density, clear primary action.
- `hover`: Wrapped in `@media (hover: hover)` so touch screens never get stuck hover states.
- `active / pressed`: Crisp feedback (`scale(0.96)` only on active enabled triggers; never on disabled controls).
- `focus-visible`: Clear accessible focus ring with `>= 3:1` contrast; never suppress without replacement.
- `loading`: Layout-matched skeleton or inline spinner; preserves container dimensions to avoid CLS.
- `empty`: Explains *why* nothing is here and offers one concrete next action.
- `error`: Human-readable cause + recovery action; inline field validation on invalid input.
- `disabled`: Visually muted, non-interactive, with reason apparent in context.
- `long-text / i18n / narrow mobile`: Tested with long strings, localized copy, and `390px` width with zero clipping or horizontal scroll.

---

## 5. Verification Verdict Scale

- **BLOCK**: Broken interaction, horizontal overflow on mobile/desktop, layout jump on state switch, unreadable contrast, fake/contradictory data, missing `prefers-reduced-motion`, or unguarded touch hover lock.
- **POLISH**: Ruler edge drift (`1–6px`), vertical icon center misalignment (`> 1px`), non-concentric radii, missing placeholders, AI-slop eyebrows/dividers/copy.
- **PASS**: All automated DOM ruler checks clean and all 4 viewports + light/dark themes visually inspected via real browser screenshots.
