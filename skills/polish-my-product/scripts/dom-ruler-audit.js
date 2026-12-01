/**
 * DOM Ruler Audit — Zero-dependency browser script for `polish-my-product`.
 *
 * Evaluates live rendered coordinates (not CSS source) inside Playwright
 * `page.evaluate(...)`, Chrome DevTools, Puppeteer, or browser DevTools console.
 *
 * Tab-switch layout-jump helper (run around a tab click):
 *   const el = document.querySelector('[data-hero-stage]') || document.querySelector('[role="tabpanel"]')?.parentElement;
 *   const hBefore = el?.getBoundingClientRect().height;
 *   // click tab...
 *   const hAfter = el?.getBoundingClientRect().height;
 *   console.log('Height delta:', Math.abs((hAfter ?? 0) - (hBefore ?? 0)));
 */
(() => {
  const innerW = window.innerWidth;
  const clientW = document.documentElement.clientWidth || innerW;
  const vvW = window.visualViewport ? Math.round(window.visualViewport.width) : clientW;
  const vvH = window.visualViewport ? Math.round(window.visualViewport.height) : window.innerHeight;
  const vvScale = window.visualViewport ? window.visualViewport.scale : 1;
  // In mobile emulation, an overflowing element inflates window.innerWidth while clientWidth/visualViewport stay at device width.
  const vw = Math.min(clientW, vvW);
  const vh = vvH;
  const docScrollWidth = Math.max(
    document.documentElement.scrollWidth,
    document.body ? document.body.scrollWidth : 0
  );
  const hasHorizontalOverflow = docScrollWidth > vw + 1 || vvScale < 0.99;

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

  function isClippedHorizontally(el) {
    let cur = el.parentElement;
    while (cur && cur !== document.body && cur !== document.documentElement) {
      const s = window.getComputedStyle(cur);
      if (s.overflowX === "hidden" || s.overflowX === "clip" || s.overflowX === "auto" || s.overflowX === "scroll") {
        const cr = cur.getBoundingClientRect();
        if (cr.right <= vw + 1.5 && cr.left >= -1.5) return true;
      }
      cur = cur.parentElement;
    }
    return false;
  }

  // 1. Horizontal overflow check (works in both desktop narrow resize and mobile device emulation)
  const overflowingElements = [];
  if (hasHorizontalOverflow) {
    for (const el of document.querySelectorAll("body *")) {
      if (!isVisible(el) || isClippedHorizontally(el)) continue;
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
  const AXIS_CONTAINER_SELECTOR = "nav, ul, ol, [role='menu'], [role='listbox'], aside";

  function isIconSvg(el) {
    if (!el || el.tagName.toLowerCase() !== "svg" || !isVisible(el)) return false;
    const sr = el.getBoundingClientRect();
    return sr.width >= 8 && sr.width <= 40 && sr.height >= 8 && sr.height <= 40;
  }

  function findItemIcon(item) {
    if (isIconSvg(item)) return item;
    return Array.from(item.querySelectorAll("svg")).find(isIconSvg) || null;
  }

  function collectAxisGroups(container) {
    const direct = Array.from(container.children).filter(isVisible);
    const directWithIcons = direct.filter((child) => Boolean(findItemIcon(child)));
    if (directWithIcons.length >= 3) {
      return [{ host: container, items: direct }];
    }
    // Support common React/Tailwind single-column wrappers inside <aside>/<nav> (e.g. aside > div > a > svg)
    const groups = [];
    const queue = direct
      .filter((child) => !child.matches(AXIS_CONTAINER_SELECTOR))
      .map((el) => ({ el, depth: 1 }));
    while (queue.length > 0) {
      const { el, depth } = queue.shift();
      const children = Array.from(el.children).filter(isVisible);
      const withIcons = children.filter((c) => Boolean(findItemIcon(c)));
      if (withIcons.length >= 3) {
        groups.push({ host: el, items: children });
        continue;
      }
      if (depth < 2) {
        for (const c of children) {
          if (!c.matches(AXIS_CONTAINER_SELECTOR)) {
            queue.push({ el: c, depth: depth + 1 });
          }
        }
      }
    }
    return groups;
  }

  const verticalIconAxes = [];
  const seenAxisHosts = new Set();
  for (const container of document.querySelectorAll(AXIS_CONTAINER_SELECTOR)) {
    if (!isVisible(container)) continue;
    for (const { host, items } of collectAxisGroups(container)) {
      if (seenAxisHosts.has(host)) continue;
      seenAxisHosts.add(host);
      const iconPoints = [];
      for (const item of items) {
        const svg = findItemIcon(item);
        if (!svg) continue;
        const sr = svg.getBoundingClientRect();
        const ir = item.getBoundingClientRect();
        iconPoints.push({
          selector: selectorOf(item),
          itemTop: Math.round(ir.top * 10) / 10,
          centerX: Math.round((sr.left + sr.width / 2) * 10) / 10,
          width: Math.round(sr.width * 10) / 10,
        });
      }
      if (iconPoints.length < 3) continue;
      // Require vertically stacked single-column items (skip horizontal rows and multi-column grids)
      const distinctRows = new Set(iconPoints.map((p) => Math.round(p.itemTop / 12)));
      if (distinctRows.size < 3 || distinctRows.size < iconPoints.length - 1) continue;

      const xs = iconPoints.map((p) => p.centerX);
      const minX = Math.min(...xs);
      const maxX = Math.max(...xs);
      const delta = Math.round((maxX - minX) * 10) / 10;
      if (delta > 1.0 && delta <= 24.0) {
        verticalIconAxes.push({
          container: selectorOf(host === container ? container : host),
          itemCount: iconPoints.length,
          minCenterX: minX,
          maxCenterX: maxX,
          deltaPx: delta,
          sampleItems: iconPoints.slice(0, 6),
        });
      }
    }
  }

  function isTransparentColor(color) {
    if (!color || color === "transparent" || color === "rgba(0, 0, 0, 0)") return true;
    const m = color.match(/rgba?\([^)]*[,/]\s*([0-9.]+)\s*\)/);
    return Boolean(m && parseFloat(m[1]) === 0);
  }

  function hasVisibleSurface(el) {
    const tag = el.tagName.toLowerCase();
    if (tag === "img" || tag === "video" || tag === "canvas" || tag === "iframe") return true;
    const s = window.getComputedStyle(el);
    const hasBg = !isTransparentColor(s.backgroundColor) || (Boolean(s.backgroundImage) && s.backgroundImage !== "none");
    const hasBorder =
      ((parseFloat(s.borderTopWidth) || 0) > 0 && s.borderTopStyle !== "none" && !isTransparentColor(s.borderTopColor)) ||
      ((parseFloat(s.borderLeftWidth) || 0) > 0 && s.borderLeftStyle !== "none" && !isTransparentColor(s.borderLeftColor));
    const hasShadow = Boolean(s.boxShadow) && s.boxShadow !== "none";
    return hasBg || hasBorder || hasShadow;
  }

  // 3. Leading-edge ruler near-misses (1px..6px drift among major blocks/cards in main/body)
  function isVisualCardBlock(el) {
    if (el.tagName.toLowerCase() !== "div") return true;
    return hasVisibleSurface(el);
  }

  const rootZone = document.querySelector("main") || document.body;
  const edgeMap = new Map();
  const blockCandidates = new Set(
    rootZone.querySelectorAll("h1, h2, h3, section, article, form, [role='region'], div")
  );
  for (const el of blockCandidates) {
    if (!isVisible(el)) continue;
    if (el.closest("table")) continue;
    if (el.tagName.toLowerCase() === "div") {
      const isDirectMainBlock = el.parentElement === rootZone && rootZone.tagName.toLowerCase() === "main";
      if (!isDirectMainBlock && !isVisualCardBlock(el)) continue;
    }
    const r = el.getBoundingClientRect();
    if (r.width < 120 || r.height < 20) continue;
    const edge = Math.round(r.left * 10) / 10;
    if (!edgeMap.has(edge)) edgeMap.set(edge, []);
    edgeMap.get(edge).push(el);
  }
  const sortedEdges = Array.from(edgeMap.keys()).sort((a, b) => a - b);
  const leadingEdgeNearMisses = [];
  for (let i = 0; i < sortedEdges.length - 1; i++) {
    const a = sortedEdges[i];
    const b = sortedEdges[i + 1];
    const diff = Math.round((b - a) * 10) / 10;
    if (diff >= 1.0 && diff <= 6.0) {
      const elsA = edgeMap.get(a);
      const elsB = edgeMap.get(b);
      // Skip pairs where every element on edge B is intentionally inset inside an element on edge A.
      const purelyNested = elsB.every((child) => elsA.some((parent) => parent.contains(child)));
      if (purelyNested) continue;
      leadingEdgeNearMisses.push({
        edgeA: a,
        edgeB: b,
        driftPx: diff,
        samplesA: elsA.slice(0, 3).map(selectorOf),
        samplesB: elsB.slice(0, 3).map(selectorOf),
      });
    }
  }

  // 4. Non-concentric nested border radii (outerRadius != innerRadius + padding + border within 3px)
  // Only compare elements that both render a visible surface so borderless/transparent children (e.g. `pre > code`) are not flagged.
  const nonConcentricRadii = [];
  for (const parent of document.querySelectorAll("body *")) {
    if (!isVisible(parent) || !hasVisibleSurface(parent)) continue;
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
      if (!isVisible(child) || !hasVisibleSurface(child)) continue;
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

  // Blocking checks gate `pass`; placeholder & overscroll findings stay explicit advisories.
  const blockingFailureCount =
    (hasHorizontalOverflow ? Math.max(1, summary.horizontalOverflowCount) : 0) +
    summary.verticalIconAxisMismatchCount +
    summary.leadingEdgeNearMissCount +
    summary.nonConcentricRadiiCount +
    summary.nestedInteractiveCount;
  const advisoryWarningCount =
    summary.missingPlaceholderCount + summary.missingOverscrollContainCount;

  return {
    viewport: {
      width: vw,
      height: vh,
      innerWidth: innerW,
      clientWidth: clientW,
      visualViewportWidth: vvW,
      visualViewportScale: Math.round(vvScale * 100) / 100,
      scrollWidth: docScrollWidth,
      hasHorizontalOverflow,
    },
    summary,
    blockingFailureCount,
    advisoryWarningCount,
    pass: blockingFailureCount === 0,
    overflowingElements,
    verticalIconAxes,
    leadingEdgeNearMisses: leadingEdgeNearMisses.slice(0, 15),
    nonConcentricRadii,
    missingPlaceholders,
    missingOverscrollContain,
    nestedInteractive,
  };
})();
