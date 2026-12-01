# Optical Alignment & Ruler-Level Craft Reference

Mechanical CSS coordinates frequently look crooked to the human eye. Apply these geometric and optical rules during `polish-my-product`.

---

## 1. Shared Alignment Rails

Pick a minimal set of vertical alignment rails per layout zone and snap every element's leading edge onto them:
- Page title, subtitle, filter bar, and top of primary content grid share the exact same `padding-inline`.
- Inside cards or form sections, align label, input border, and helper/error text on one leading rail — never mix unpadded headers with indented cards (`4px` drift looks sloppy).
- Nesting indentation follows one consistent step token (e.g., `16px` per tree/section level).

---

## 2. Vertical Icon Center Axis (Navs, Menus, Lists, Settings)

Never place variable-width `<svg>` icons directly next to text without a fixed slot — wide icons (`20x16`) and narrow icons (`14x18`) shift the text start column and break vertical icon centering.

```tsx
// Good: identical fixed square icon slot keeps every icon center X identical
<a className="flex items-center gap-2.5 px-3 py-2">
  <span className="flex h-5 w-5 shrink-0 items-center justify-center">
    <Icon className="h-4 w-4" />
  </span>
  <span>Analytics</span>
</a>
```

- **Tolerance**: All vertically stacked leading icons in a nav, sidebar, menu, or settings list must share `iconCenterX = rect.left + rect.width / 2` within **`<= 0.5–1.0px`**.
- **Consistent Stroke Weight**: Use one icon library per surface and scale stroke weight to match adjacent text weight:
  - Regular (`400`) -> `1.5px` stroke
  - Medium (`500`) -> `1.75px` stroke
  - Semibold (`600`) -> `2.0px` stroke
  - Bold (`700`) -> `2.25–2.5px` stroke

---

## 3. Optical Over Mathematical Centering

| Element | Why Math Looks Wrong | Optical Correction |
| :--- | :--- | :--- |
| **Button with text + trailing/leading icon** | Glyphs carry visual whitespace inside their SVG box, making the icon side look heavier or farther from the edge | Give the icon side `2px` less inline padding (e.g., `ps-4 pe-3.5` for trailing icon) |
| **Play / Send / Forward triangle** | Triangle mass sits near the flat base, pulling the visual center away from the tip | Shift glyph `1–2px` toward the pointed tip (`translate-x-[1.5px]`) |
| **Icon + single-line label baseline** | Bounding-box centering aligns ascenders/descenders rather than cap-height | Visually verify icon aligns to optical cap-height of the adjacent label (`translate-y-[-0.5px]` if needed) |
| **Circular vs square badges/avatars** | Circles carry less corner mass than squares of identical `width/height` | Slightly bump circular avatar/icon diameter (`~1–2px`) when paired beside square chips |
| **Caps-heavy numbers & counters** | Variable-width digits (`1` vs `8`) jitter vertically across rows and horizontally during updates | Always set `font-variant-numeric: tabular-nums` on tables, KPIs, prices, and timers |

---

## 4. Concentric Border Radius

Nested rounded surfaces sharing even inset padding must use concentric curves:

```text
outerRadius = innerRadius + padding + borderWidth
```

- **Good**: Outer card `rounded-2xl` (`16px`), padding `p-2` (`8px`), inner surface `rounded-lg` (`8px`) -> `8 + 8 = 16px`.
- **Bad**: Both outer card and padded inner card use `rounded-xl` (`12px`), creating pinched corner arcs.
- **Cutoff**: Once inset padding exceeds `24px` (or padding is intentionally asymmetric), treat them as independent surfaces with their own radius tokens.

---

## 5. Zero-Layout-Shift Interactive Switchers

When tabs, segmented controls, or interactive showcases live inside a Hero or summary card:
1. Measure rendered heights across **every tab/state** at both desktop (`1440px`) and mobile (`390px`).
2. Lock the showcase stage via CSS grid stacking (`grid-cols-1` with all panels occupying `col-start-1 row-start-1`, inactive hidden via `invisible`/`inert` or matched `min-h-[...]` / `aspect-[...]`), or constrain panel content evenly so switching tabs produces **`0px` container height delta**.
