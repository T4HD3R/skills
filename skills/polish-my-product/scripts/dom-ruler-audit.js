/**
 * DOM Ruler Audit — Zero-dependency browser script for `polish-my-product`.
 *
 * Evaluates live rendered coordinates (not CSS source) inside Playwright
 * `page.evaluate(...)`, Chrome DevTools, Puppeteer, or browser DevTools console.
 *
 * `overflowReason` explains a horizontal-overflow failure. When the document
 * is wider than the viewport but no element border box crosses the edge,
 * `overflowingElements` is empty and `overflowReason` says so in plain text.
 * Child boxes dragged along by an overflowing parent are omitted.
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

  function escapeAttrVal(v) {
    return String(v).replace(/["\\]/g, "\\$&").slice(0, 32);
  }

  function baseSelectorOf(el) {
    if (!el || !el.tagName) return "<unknown>";
    const tag = el.tagName.toLowerCase();
    if (el.id) return `${tag}#${el.id}`;
    for (const attr of ["data-testid", "data-slot", "name", "aria-label"]) {
      const val = (el.getAttribute(attr) || "").trim();
      if (val) return `${tag}[${attr}="${escapeAttrVal(val)}"]`;
    }
    const cls = classListOf(el)
      .trim()
      .split(/\s+/)
      .filter(Boolean)
      .slice(0, 2)
      .map((c) => `.${c}`)
      .join("");
    return `${tag}${cls}`;
  }

  function hasUniqueHandle(el) {
    if (!el || !el.tagName) return false;
    if (el.id) return true;
    return ["data-testid", "data-slot", "name", "aria-label"].some((a) => Boolean((el.getAttribute(a) || "").trim()));
  }

  function nthOfTypeSuffix(el) {
    const parent = el.parentElement;
    if (!parent) return "";
    const sameTag = Array.from(parent.children).filter((c) => c.tagName === el.tagName);
    if (sameTag.length <= 1) return "";
    return `:nth-of-type(${sameTag.indexOf(el) + 1})`;
  }

  function selectorOf(el) {
    if (!el || !el.tagName) return "<unknown>";
    const self = baseSelectorOf(el);
    if (hasUniqueHandle(el)) return self;
    const parent = el.parentElement;
    if (!parent || parent === document.body || parent === document.documentElement) {
      return `${self}${nthOfTypeSuffix(el)}`;
    }
    return `${baseSelectorOf(parent)} > ${self}${nthOfTypeSuffix(el)}`;
  }

  function textSnippetOf(el) {
    const raw = (el.textContent || "").replace(/\s+/g, " ").trim();
    if (!raw) return "";
    return raw.length > 40 ? `${raw.slice(0, 37)}...` : raw;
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

  // 1. Horizontal overflow check with root-cause attribution (min-width, nowrap, fixed/intrinsic width)
  const INTRINSIC_WIDE_TAGS = new Set(["table", "pre", "img", "svg", "canvas", "iframe", "video"]);

  function inspectOverflowCauses(el, rect) {
    const s = window.getComputedStyle(el);
    const causes = [];
    const minW = parseFloat(s.minWidth) || 0;
    const parent = el.parentElement;
    let parentContentW = vw;
    if (parent) {
      const pr = parent.getBoundingClientRect();
      const ps = window.getComputedStyle(parent);
      parentContentW = Math.max(
        0,
        pr.width -
          (parseFloat(ps.borderLeftWidth) || 0) -
          (parseFloat(ps.borderRightWidth) || 0) -
          (parseFloat(ps.paddingLeft) || 0) -
          (parseFloat(ps.paddingRight) || 0)
      );
    }
    if (minW > Math.min(vw, parentContentW || vw) + 1) {
      causes.push(`min-width: ${Math.round(minW)}px`);
    }
    if (s.whiteSpace === "nowrap" && (el.scrollWidth > vw + 1 || rect.width > vw + 1)) {
      causes.push("white-space: nowrap");
    }
    if (INTRINSIC_WIDE_TAGS.has(el.tagName.toLowerCase()) && rect.width > vw + 1) {
      causes.push(`wide <${el.tagName.toLowerCase()}> (${Math.round(rect.width)}px)`);
    }
    if (el.scrollWidth > el.clientWidth + 2 && rect.right > vw + 1.5) {
      causes.push(`scrollWidth ${Math.round(el.scrollWidth)}px > clientWidth ${Math.round(el.clientWidth)}px`);
    }
    const inlineW = (el.style && el.style.width) || "";
    if (inlineW && !inlineW.includes("%") && rect.width > vw + 1) {
      causes.push(`inline width: ${inlineW}`);
    }
    if (causes.length === 0 && rect.width > vw + 1) {
      const hasOverflowingChild = Array.from(el.children).some((c) => {
        if (!isVisible(c)) return false;
        const cr = c.getBoundingClientRect();
        return cr.right > vw + 1.5 || cr.left < -1.5;
      });
      if (!hasOverflowingChild) {
        causes.push(`width: ${Math.round(rect.width)}px`);
      }
    }
    return { causes, minW: minW > 0 ? Math.round(minW * 10) / 10 : null };
  }

  const overflowingElements = [];
  // Set whenever the document is wider than the viewport, including the case where
  // no element's border box crosses the edge (scrollWidth 400 vs viewport 390).
  let overflowReason = "";
  if (hasHorizontalOverflow) {
    const rawOverflow = [];
    const scanNodes = [];
    if (document.documentElement) scanNodes.push(document.documentElement);
    if (document.body) scanNodes.push(document.body);
    for (const el of document.querySelectorAll("body *")) scanNodes.push(el);

    for (const el of scanNodes) {
      if (!isVisible(el) || isClippedHorizontally(el)) continue;
      const r = el.getBoundingClientRect();
      const s = window.getComputedStyle(el);
      const marginLeft = parseFloat(s.marginLeft) || 0;
      const marginRight = parseFloat(s.marginRight) || 0;
      const marginBoxLeft = r.left - marginLeft;
      const marginBoxRight = r.right + marginRight;
      const borderOverflows = r.right > vw + 1.5 || r.left < -1.5;
      const marginOverflows = marginBoxRight > vw + 1.5 || marginBoxLeft < -1.5;
      if (!borderOverflows && !marginOverflows) continue;
      const { causes, minW } = inspectOverflowCauses(el, r);
      if (!borderOverflows && marginRight > 0 && marginBoxRight > vw + 1.5) {
        causes.push(`margin-right: ${Math.round(marginRight)}px`);
      }
      if (!borderOverflows && marginLeft > 0 && marginBoxLeft < -1.5) {
        causes.push(`margin-left: ${Math.round(marginLeft)}px`);
      }
      rawOverflow.push({ el, rect: r, causes, minW });
    }

    // Explanatory causes name a layout rule. A bare `width:` is weak: leaves inside a
    // wide parent all receive one, and listing every one of them is noise.
    const EXPLANATORY_PREFIXES = ["min-width", "white-space", "wide <", "inline width", "scrollWidth", "margin-"];
    function explanatoryKinds(item) {
      const kinds = new Set();
      for (const cause of item.causes) {
        const hit = EXPLANATORY_PREFIXES.find((prefix) => cause.startsWith(prefix));
        if (hit) kinds.add(hit);
      }
      return kinds;
    }
    function containedBy(inner, outer) {
      return inner.rect.right <= outer.rect.right + 1.5 && inner.rect.left >= outer.rect.left - 1.5;
    }
    function coveringAncestors(item) {
      const found = [];
      let anc = item.el.parentElement;
      while (anc) {
        const hit = rawOverflow.find((other) => other.el === anc);
        if (hit && containedBy(item, hit)) found.push(hit);
        anc = anc.parentElement;
      }
      return found;
    }
    const isDocBox = (el) => el === document.documentElement || el === document.body;
    const filtered = rawOverflow.filter((item) => {
      // html/body usually stretch to fit a descendant. Report the descendant, not the document box.
      if (isDocBox(item.el) && rawOverflow.some((other) => !isDocBox(other.el) && item.el.contains(other.el))) {
        return false;
      }
      const mine = explanatoryKinds(item);
      // Drop a box that sits entirely inside an overflowing ancestor which already
      // explains every layout cause this box has (children dragged along for the ride).
      const covered = coveringAncestors(item).some((anc) => {
        const theirs = explanatoryKinds(anc);
        for (const kind of mine) {
          if (!theirs.has(kind)) return false;
        }
        return true;
      });
      if (covered) return false;
      // Drop a stretched shell when a descendant has the real rule (min-width, nowrap, ...).
      if (mine.size === 0) {
        const hasExplainedDescendant = rawOverflow.some(
          (other) => other.el !== item.el && item.el.contains(other.el) && explanatoryKinds(other).size > 0
        );
        if (hasExplainedDescendant) return false;
      }
      return true;
    });
    filtered.sort((a, b) => explanatoryKinds(b).size - explanatoryKinds(a).size || b.rect.right - a.rect.right);
    for (const item of filtered.slice(0, 15)) {
      let causes = item.causes;
      if (causes.length === 0 && item.rect.width > vw + 1) {
        causes = [`width: ${Math.round(item.rect.width)}px`];
      }
      const entry = {
        selector: selectorOf(item.el),
        left: Math.round(item.rect.left * 10) / 10,
        right: Math.round(item.rect.right * 10) / 10,
        width: Math.round(item.rect.width * 10) / 10,
        causes: causes.length > 0 ? causes : ["exceeds viewport"],
      };
      if (item.minW !== null) entry.minWidth = item.minW;
      const snippet = textSnippetOf(item.el);
      if (snippet) entry.text = snippet;
      overflowingElements.push(entry);
    }

    const deltaPx = Math.round((docScrollWidth - vw) * 10) / 10;
    if (overflowingElements.length === 0) {
      overflowReason =
        `Document scrollWidth is ${Math.round(docScrollWidth)}px, ${deltaPx}px past the ${Math.round(vw)}px viewport, ` +
        "but no visible element's border box crosses that edge, so overflowingElements is empty. " +
        "The extra width sits on the document itself (often a scrollbar gutter, a ::before/::after box, or margin on html/body).";
    } else {
      const top = overflowingElements[0];
      overflowReason =
        `${overflowingElements.length} element(s) extend past the ${Math.round(vw)}px viewport ` +
        `(scrollWidth ${Math.round(docScrollWidth)}px, +${deltaPx}px). First: ${top.selector} (${top.causes.join(", ")}).`;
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
      // Flag accidental 1px..12px axis drift while allowing intentional >= 12px tree indentation rails.
      const sortedXs = [...xs].sort((a, b) => a - b);
      let driftPx = 0;
      for (let i = 0; i < sortedXs.length; i++) {
        for (let j = i + 1; j < sortedXs.length; j++) {
          const gap = Math.round((sortedXs[j] - sortedXs[i]) * 10) / 10;
          if (gap > 1.0 && gap < 12.0 && gap > driftPx) {
            driftPx = gap;
          }
        }
      }
      if (driftPx > 1.0) {
        verticalIconAxes.push({
          container: selectorOf(host === container ? container : host),
          itemCount: iconPoints.length,
          minCenterX: minX,
          maxCenterX: maxX,
          deltaPx: driftPx,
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

  function isHorizontallyCentered(el, rect) {
    const parent = el.parentElement;
    if (!parent) return false;
    const pr = parent.getBoundingClientRect();
    const ps = window.getComputedStyle(parent);
    // Measure inset against the parent's content box (excluding padding + border)
    // so full-width blocks inside padded containers are not misclassified as centered.
    const contentLeft = pr.left + (parseFloat(ps.borderLeftWidth) || 0) + (parseFloat(ps.paddingLeft) || 0);
    const contentRight = pr.right - (parseFloat(ps.borderRightWidth) || 0) - (parseFloat(ps.paddingRight) || 0);
    const leftGap = rect.left - contentLeft;
    const rightGap = contentRight - rect.right;
    return leftGap > 16 && rightGap > 16 && Math.abs(leftGap - rightGap) <= 2.5;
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
    if (isHorizontallyCentered(el, r)) continue;
    const edge = Math.round(r.left * 10) / 10;
    if (!edgeMap.has(edge)) edgeMap.set(edge, []);
    edgeMap.get(edge).push({ el, rect: r });
  }
  const sortedEdges = Array.from(edgeMap.keys()).sort((a, b) => a - b);
  const proximityLimit = Math.max(vh, 720);
  const leadingEdgeNearMisses = [];
  for (let i = 0; i < sortedEdges.length - 1; i++) {
    const a = sortedEdges[i];
    const b = sortedEdges[i + 1];
    const diff = Math.round((b - a) * 10) / 10;
    if (diff >= 1.0 && diff <= 6.0) {
      const itemsA = edgeMap.get(a);
      const itemsB = edgeMap.get(b);
      const relatedA = [];
      const relatedB = [];
      for (const ia of itemsA) {
        for (const ib of itemsB) {
          if (ia.el.contains(ib.el) || ib.el.contains(ia.el)) continue;
          const vDist = Math.max(0, Math.max(ia.rect.top - ib.rect.bottom, ib.rect.top - ia.rect.bottom));
          if (vDist <= proximityLimit) {
            if (!relatedA.includes(ia.el)) relatedA.push(ia.el);
            if (!relatedB.includes(ib.el)) relatedB.push(ib.el);
          }
        }
      }
      if (relatedA.length === 0 || relatedB.length === 0) continue;
      leadingEdgeNearMisses.push({
        edgeA: a,
        edgeB: b,
        driftPx: diff,
        samplesA: relatedA.slice(0, 3).map(selectorOf),
        samplesB: relatedB.slice(0, 3).map(selectorOf),
      });
    }
  }

  // 4. Non-concentric nested border radii (outerRadius != innerRadius + padding + border within 3px)
  // Only compare visible surfaces where the child frames at least one corner at symmetric inset padding,
  // clamping pill/circle radii and skipping standalone pill badges or small leaf controls inside rectangular cards.
  function cornerRadiusInfo(rawCss, rect) {
    const halfMin = Math.min(rect.width, rect.height) / 2;
    if (!rawCss) return { effective: 0, isPillOrCircle: false };
    const token = String(rawCss).trim().split(/\s+/)[0] || "0";
    const raw = token.endsWith("%")
      ? ((parseFloat(token) || 0) / 100) * Math.min(rect.width, rect.height)
      : parseFloat(token) || 0;
    return {
      effective: Math.round(Math.min(raw, halfMin) * 10) / 10,
      isPillOrCircle: halfMin > 0 && raw >= halfMin - 0.5,
    };
  }

  const CORNER_SPECS = [
    { prop: "borderTopLeftRadius", padX: "paddingLeft", padY: "paddingTop", bX: "borderLeftWidth", bY: "borderTopWidth", dx: (pr, cr) => cr.left - pr.left, dy: (pr, cr) => cr.top - pr.top },
    { prop: "borderTopRightRadius", padX: "paddingRight", padY: "paddingTop", bX: "borderRightWidth", bY: "borderTopWidth", dx: (pr, cr) => pr.right - cr.right, dy: (pr, cr) => cr.top - pr.top },
    { prop: "borderBottomRightRadius", padX: "paddingRight", padY: "paddingBottom", bX: "borderRightWidth", bY: "borderBottomWidth", dx: (pr, cr) => pr.right - cr.right, dy: (pr, cr) => pr.bottom - cr.bottom },
    { prop: "borderBottomLeftRadius", padX: "paddingLeft", padY: "paddingBottom", bX: "borderLeftWidth", bY: "borderBottomWidth", dx: (pr, cr) => cr.left - pr.left, dy: (pr, cr) => pr.bottom - cr.bottom },
  ];

  const nonConcentricRadii = [];
  for (const parent of document.querySelectorAll("body *")) {
    if (!isVisible(parent) || !hasVisibleSurface(parent)) continue;
    const ps = window.getComputedStyle(parent);
    const pr = parent.getBoundingClientRect();
    const padL = parseFloat(ps.paddingLeft) || 0;
    const padR = parseFloat(ps.paddingRight) || 0;
    const padT = parseFloat(ps.paddingTop) || 0;
    const padB = parseFloat(ps.paddingBottom) || 0;
    const bL = parseFloat(ps.borderLeftWidth) || 0;
    const bR = parseFloat(ps.borderRightWidth) || 0;
    const bT = parseFloat(ps.borderTopWidth) || 0;
    const bB = parseFloat(ps.borderBottomWidth) || 0;
    const contentW = pr.width - bL - bR - padL - padR;
    const contentH = pr.height - bT - bB - padT - padB;
    if (contentW <= 0 || contentH <= 0) continue;

    for (const child of parent.children) {
      if (!isVisible(child) || !hasVisibleSurface(child)) continue;
      const cs = window.getComputedStyle(child);
      const cr = child.getBoundingClientRect();

      const hugged = [];
      for (const spec of CORNER_SPECS) {
        const px = parseFloat(ps[spec.padX]) || 0;
        const py = parseFloat(ps[spec.padY]) || 0;
        const bx = parseFloat(ps[spec.bX]) || 0;
        const by = parseFloat(ps[spec.bY]) || 0;
        if (Math.min(px, py) < 4 || Math.max(px, py) > 24 || Math.abs(px - py) > 4) continue;
        if (Math.abs(spec.dx(pr, cr) - (px + bx)) <= 2.5 && Math.abs(spec.dy(pr, cr) - (py + by)) <= 2.5) {
          hugged.push({ spec, pad: Math.min(px, py), borderW: Math.min(bx, by) });
        }
      }
      // Require the child to frame a full side (>= 2 corners) or a major quadrant (>= 45% of both axes).
      const isFramedSurface =
        hugged.length >= 2 ||
        (hugged.length === 1 && cr.width >= contentW * 0.45 && cr.height >= contentH * 0.45);
      if (!isFramedSurface) continue;

      let mismatch = null;
      for (const h of hugged) {
        const outerInfo = cornerRadiusInfo(ps[h.spec.prop], pr);
        const innerInfo = cornerRadiusInfo(cs[h.spec.prop], cr);
        if (outerInfo.effective < 6 || innerInfo.effective < 4) continue;
        if (innerInfo.isPillOrCircle && !outerInfo.isPillOrCircle) continue;
        const expectedOuter = Math.round((innerInfo.effective + h.pad + h.borderW) * 10) / 10;
        if (Math.abs(outerInfo.effective - expectedOuter) > 3.0) {
          mismatch = {
            parent: selectorOf(parent),
            child: selectorOf(child),
            outerR: outerInfo.effective,
            innerR: innerInfo.effective,
            pad: h.pad,
            expectedOuterR: expectedOuter,
          };
          break;
        }
      }
      if (mismatch) {
        nonConcentricRadii.push(mismatch);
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
    overflowReason,
    overflowingElements,
    verticalIconAxes,
    leadingEdgeNearMisses: leadingEdgeNearMisses.slice(0, 15),
    nonConcentricRadii,
    missingPlaceholders,
    missingOverscrollContain,
    nestedInteractive,
  };
})();
