/**
 * DOM Ruler Audit — Zero-dependency browser script for `polish-my-product`.
 *
 * Evaluates live rendered coordinates (not CSS source) inside Playwright
 * `page.evaluate(...)`, Chrome DevTools `evaluate_script`, ego-browser, or DevTools console.
 *
 * Tab-switch layout-jump helper (run around a tab click):
 *   const el = document.querySelector('[data-hero-stage]') || document.querySelector('[role="tabpanel"]')?.parentElement;
 *   const hBefore = el?.getBoundingClientRect().height;
 *   // click tab...
 *   const hAfter = el?.getBoundingClientRect().height;
 *   console.log('Height delta:', Math.abs((hAfter ?? 0) - (hBefore ?? 0)));
 */
(() => {
  const vw = window.innerWidth;
  const vh = window.innerHeight;
  const docScrollWidth = document.documentElement.scrollWidth;

  function classListOf(el) {
    if (!el) return "";
    if (typeof el.className === "string") return el.className;
    return el.getAttribute("class") || "";
  }

  function selectorOf(el) {
    if (!el || !el.tagName) return "<unknown>";
    const tag = el.tagName.toLowerCase();
    const id = el.id ? `#${el.id}` : "";
    const cls = classListOf(el)
      .trim()
      .split(/\s+/)
      .filter(Boolean)
      .slice(0, 2)
      .map((c) => `.${c}`)
      .join("");
    return `${tag}${id}${cls}`;
  }

  function isVisible(el) {
    if (!el || !(el instanceof Element)) return false;
    const style = window.getComputedStyle(el);
    if (style.display === "none" || style.visibility === "hidden" || parseFloat(style.opacity) === 0) {
      return false;
    }
    const r = el.getBoundingClientRect();
    return r.width > 0.5 && r.height > 0.5;
  }

  // 1. Horizontal overflow check
  const overflowingElements = [];
  if (docScrollWidth > vw + 1) {
    for (const el of document.querySelectorAll("body *")) {
      if (!isVisible(el)) continue;
      const r = el.getBoundingClientRect();
      if (r.right > vw + 1.5 || r.left < -1.5) {
        overflowingElements.push({
          selector: selectorOf(el),
          left: Math.round(r.left * 10) / 10,
          right: Math.round(r.right * 10) / 10,
          width: Math.round(r.width * 10) / 10,
        });
        if (overflowingElements.length >= 15) break;
      }
    }
  }

  // 2. Vertical icon center-axis alignment inside navs, lists, menus, sidebars
  const verticalIconAxes = [];
  const axisContainers = document.querySelectorAll("nav, ul, ol, [role='menu'], [role='listbox'], aside");
  for (const container of axisContainers) {
    if (!isVisible(container)) continue;
    const items = Array.from(container.children).filter(isVisible);
    if (items.length < 3) continue;
    const iconPoints = [];
    for (const item of items) {
      // Pick first visible SVG inside each direct item (skip large decorative charts > 48px)
      const svg = Array.from(item.querySelectorAll("svg")).find((s) => {
        if (!isVisible(s)) return false;
        const sr = s.getBoundingClientRect();
        return sr.width >= 8 && sr.width <= 40 && sr.height >= 8 && sr.height <= 40;
      });
      if (!svg) continue;
      const sr = svg.getBoundingClientRect();
      const ir = item.getBoundingClientRect();
      // Only group vertically stacked items (rough vertical separation)
      iconPoints.push({
        selector: selectorOf(item),
        itemTop: Math.round(ir.top * 10) / 10,
        centerX: Math.round((sr.left + sr.width / 2) * 10) / 10,
        width: Math.round(sr.width * 10) / 10,
      });
    }
    if (iconPoints.length < 3) continue;
    // Check that items are vertically stacked rather than a horizontal row
    const distinctRows = new Set(iconPoints.map((p) => Math.round(p.itemTop / 12)));
    if (distinctRows.size < 3) continue;

    const xs = iconPoints.map((p) => p.centerX);
    const minX = Math.min(...xs);
    const maxX = Math.max(...xs);
    const delta = Math.round((maxX - minX) * 10) / 10;
    if (delta > 1.0) {
      verticalIconAxes.push({
        container: selectorOf(container),
        itemCount: iconPoints.length,
        minCenterX: minX,
        maxCenterX: maxX,
        deltaPx: delta,
        sampleItems: iconPoints.slice(0, 6),
      });
    }
  }

  // 3. Leading-edge ruler near-misses (1px..6px drift among major blocks in main/body)
  const rootZone = document.querySelector("main") || document.body;
  const edgeMap = new Map();
  for (const el of rootZone.querySelectorAll("h1, h2, h3, section, article, form, [role='region']")) {
    if (!isVisible(el)) continue;
    const r = el.getBoundingClientRect();
    if (r.width < 120) continue;
    const edge = Math.round(r.left * 10) / 10;
    if (!edgeMap.has(edge)) edgeMap.set(edge, []);
    edgeMap.get(edge).push(selectorOf(el));
  }
  const sortedEdges = Array.from(edgeMap.keys()).sort((a, b) => a - b);
  const leadingEdgeNearMisses = [];
  for (let i = 0; i < sortedEdges.length - 1; i++) {
    const a = sortedEdges[i];
    const b = sortedEdges[i + 1];
    const diff = Math.round((b - a) * 10) / 10;
    if (diff >= 1.0 && diff <= 6.0) {
      leadingEdgeNearMisses.push({
        edgeA: a,
        edgeB: b,
        driftPx: diff,
        samplesA: edgeMap.get(a).slice(0, 3),
        samplesB: edgeMap.get(b).slice(0, 3),
      });
    }
  }

  // 4. Non-concentric nested border radii (outerRadius != innerRadius + padding within 3px)
  const nonConcentricRadii = [];
  for (const parent of document.querySelectorAll("body *")) {
    if (!isVisible(parent)) continue;
    const ps = window.getComputedStyle(parent);
    const outerR = parseFloat(ps.borderTopLeftRadius) || 0;
    const pad = Math.min(
      parseFloat(ps.paddingTop) || 0,
      parseFloat(ps.paddingLeft) || 0,
      parseFloat(ps.paddingRight) || 0,
      parseFloat(ps.paddingBottom) || 0
    );
    const borderW = parseFloat(ps.borderTopWidth) || 0;
    if (outerR < 6 || pad < 4 || pad > 24) continue;
    for (const child of parent.children) {
      if (!isVisible(child)) continue;
      const cs = window.getComputedStyle(child);
      const innerR = parseFloat(cs.borderTopLeftRadius) || 0;
      if (innerR < 4) continue;
      const expectedOuter = Math.round((innerR + pad + borderW) * 10) / 10;
      if (Math.abs(outerR - expectedOuter) > 3.0) {
        nonConcentricRadii.push({
          parent: selectorOf(parent),
          child: selectorOf(child),
          outerR,
          innerR,
          pad,
          expectedOuterR: expectedOuter,
        });
        break;
      }
    }
    if (nonConcentricRadii.length >= 15) break;
  }

  // 5. Missing placeholders on visible text-entry fields
  const missingPlaceholders = [];
  const textTypes = new Set(["text", "email", "search", "url", "tel", "password", "number"]);
  for (const field of document.querySelectorAll("input, textarea")) {
    if (!isVisible(field)) continue;
    if (field.tagName === "INPUT") {
      const t = (field.getAttribute("type") || "text").toLowerCase();
      if (!textTypes.has(t)) continue;
    }
    if (!(field.getAttribute("placeholder") || "").trim()) {
      missingPlaceholders.push(selectorOf(field));
      if (missingPlaceholders.length >= 15) break;
    }
  }

  // 6. Scrollable overlays missing overscroll-behavior: contain
  const missingOverscrollContain = [];
  for (const overlay of document.querySelectorAll("[role='dialog'], [role='menu'], dialog, aside")) {
    if (!isVisible(overlay)) continue;
    const s = window.getComputedStyle(overlay);
    const isScrollableY =
      (s.overflowY === "auto" || s.overflowY === "scroll") &&
      overlay.scrollHeight > overlay.clientHeight + 2;
    if (isScrollableY && s.overscrollBehaviorY !== "contain" && s.overscrollBehaviorY !== "none") {
      missingOverscrollContain.push({
        selector: selectorOf(overlay),
        overscrollBehaviorY: s.overscrollBehaviorY,
      });
    }
  }

  // 7. Nested interactive elements (<button> or <a> inside another <button> or <a>)
  const nestedInteractive = [];
  for (const el of document.querySelectorAll("button, a[href]")) {
    if (!isVisible(el)) continue;
    const parentInteractive = el.parentElement?.closest("button, a[href]");
    if (parentInteractive && isVisible(parentInteractive)) {
      nestedInteractive.push({
        outer: selectorOf(parentInteractive),
        inner: selectorOf(el),
      });
      if (nestedInteractive.length >= 10) break;
    }
  }

  const summary = {
    horizontalOverflowCount: overflowingElements.length,
    verticalIconAxisMismatchCount: verticalIconAxes.length,
    leadingEdgeNearMissCount: leadingEdgeNearMisses.length,
    nonConcentricRadiiCount: nonConcentricRadii.length,
    missingPlaceholderCount: missingPlaceholders.length,
    missingOverscrollContainCount: missingOverscrollContain.length,
    nestedInteractiveCount: nestedInteractive.length,
  };

  return {
    viewport: { width: vw, height: vh, scrollWidth: docScrollWidth, hasHorizontalOverflow: docScrollWidth > vw + 1 },
    summary,
    pass:
      summary.horizontalOverflowCount === 0 &&
      summary.verticalIconAxisMismatchCount === 0 &&
      summary.nestedInteractiveCount === 0,
    overflowingElements,
    verticalIconAxes,
    leadingEdgeNearMisses: leadingEdgeNearMisses.slice(0, 15),
    nonConcentricRadii,
    missingPlaceholders,
    missingOverscrollContain,
    nestedInteractive,
  };
})();
