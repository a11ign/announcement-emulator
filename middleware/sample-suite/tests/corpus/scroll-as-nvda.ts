import type { ElementHandle } from "@playwright/test";

import type { Box, PageWithScrolled, PartOfResult, Shown, WithinOptions } from "./scroll-as-nvda.types.ts";

// NVDA scrolls what its caret lands on into view before it focuses it (browseMode.py:1973; NVDA+Space then focuses it, :791), and a script's `focus()` does not scroll as that does: it takes a partly hidden field to the nearest edge, and not
// at all sideways (element.cc:9219). So the walk scrolls its field as Chromium does for NVDA, box by box (A11-1123).

/** Scrolls to `target` as NVDA does to what it lands on (browseMode.py:1973), through every frame that holds it. Gives whether a box was moved. */
export async function scrollToAsNvda(target: ElementHandle<Node>): Promise<boolean> {
  let element = target;
  let frame = (await element.ownerFrame())!;
  let inner: Box | null = null;
  let isMoved = false;
  for (;;) {
    const boxes = await frame.evaluateHandle(boxTree);
    const shown: Shown = await element.evaluate(scrollAsNvda, { inner, boxes });
    await boxes.dispose();
    inner = shown.left;
    isMoved ||= shown.moved;
    const parent = frame.parentFrame();
    if (!inner || !parent) return isMoved;
    element = (await frame.frameElement()) as ElementHandle<Element>;
    frame = parent;
  }
}

/**
 * How the boxes of a document hold one another, for `scrollAsNvda`. Runs in the page, so it takes nothing from this file.
 *
 * `holdsFixed` says whether a fixed box inside an element is placed in it, and not in the window: Chromium's `ComputeIsFixedContainer` (layout_object.cc:2025). An element with `display: contents` has no box.
 * A filter or backdrop filter holds on any box but the root's (:2032, :2038), and an SVG `foreignObject` always does (:2057), as a `marquee` does by its shadow tree. An inline box (ruby and its text are ones; a `fieldset` is never one) takes neither a transform (`HasTransformRelatedProperty`,
 * computed_style.h:2315; `preserve-3d`, :2072) nor layout or paint containment (:2078, layout_box.h:1114), which a table's row and row group do not take either (layout_table_row.h:94, layout_table_section.h:88).
 * `content-visibility` gives both and leaves the computed `contain` as it was (`EffectiveContainment`, computed_style.h:1690).
 *
 * `isAbsoluteContainer` is `ComputeIsAbsoluteContainer` (layout_object.cc:2088): what is positioned, what says it will be, and what holds fixed boxes.
 */
function boxTree() {
  const root = document.scrollingElement ?? document.documentElement;
  // only a shadow root has a `host`: `document.host` is whatever element a page has named `host`
  const parentOf = (of: Element): Element | null => {
    const at = of.getRootNode();
    return of.assignedSlot ?? of.parentElement ?? (at instanceof ShadowRoot ? at.host : null);
  };
  const willChange = (style: CSSStyleDeclaration, names: RegExp) => style.willChange.split(", ").some((name) => names.test(name));
  const isContainerByFilterOrSvg = (of: Element, style: CSSStyleDeclaration) =>
    of instanceof SVGForeignObjectElement || of instanceof HTMLMarqueeElement
    || (of !== document.documentElement && ([style.filter, style.backdropFilter].some((value) => value !== "none") || willChange(style, /^((-webkit-)?filter|backdrop-filter)$/)));
  const isTransformed = (style: CSSStyleDeclaration) =>
    [style.transform, style.translate, style.rotate, style.scale, style.perspective, style.offsetPath].some((value) => value !== "none")
    || style.transformStyle === "preserve-3d" || !/^(normal|auto)?$/.test(style.offsetPosition) || willChange(style, /^((-webkit-)?(transform|transform-style|perspective)|translate|rotate|scale|offset-path|offset-position)$/);
  const isContained = (style: CSSStyleDeclaration) =>
    !/^table-(row|row-group|header-group|footer-group)$/.test(style.display)
    && (/paint|layout|strict|content/.test(style.contain) || style.contentVisibility !== "visible" || willChange(style, /^contain$/));
  const holdsFixed = (of: Element) => {
    const style = getComputedStyle(of);
    if (style.display === "contents") return false;
    if (isContainerByFilterOrSvg(of, style)) return true;
    const isInline = /^(inline|inline list-item|ruby|ruby-text)$/.test(style.display) && !(of instanceof HTMLFieldSetElement);
    return !isInline && (isTransformed(style) || isContained(style));
  };
  const isAbsoluteContainer = (of: Element) => getComputedStyle(of).position !== "static" || willChange(getComputedStyle(of), /^position$/) || holdsFixed(of);
  const containingBlockOf = (of: Element): Element | null => {
    const position = getComputedStyle(of).position;
    // what is in the top layer is held by the window, whatever is around it in the document
    if (of.matches(":modal, :popover-open")) return position === "fixed" ? null : document.documentElement;
    let at = parentOf(of);
    if (position === "absolute") while (at && at !== document.documentElement && !isAbsoluteContainer(at)) at = parentOf(at);
    if (position !== "fixed") return at;
    while (at && !holdsFixed(at)) at = parentOf(at);
    return at;      // null: fixed to the window, which no scroll of the document moves
  };
  const isScroller = (of: Element) => {
    const style = getComputedStyle(of);
    // the body's `overflow` is the window's where the root element has none of its own
    const isWindows = of === document.body && getComputedStyle(document.documentElement).overflow === "visible";
    return of !== root && of !== document.documentElement && !isWindows && style.display !== "inline" && [style.overflowX, style.overflowY].some((value) => value !== "visible" && value !== "clip");
  };
  // the `scroll-margin` Chromium keeps the whole way out is that of the box that holds the object, not the object's own
  const marginOf = (of: Element | null): Box => {
    const style = of && getComputedStyle(of);
    const [top, right, bottom, left] = [style?.scrollMarginTop, style?.scrollMarginRight, style?.scrollMarginBottom, style?.scrollMarginLeft].map((value) => Number.parseFloat(value ?? "0")) as [number, number, number, number];
    return { left, top, right, bottom };
  };
  // NVDA's object may be a run of text: its own box is shown, and the element that holds it is the first that may scroll
  const partOf = (target: Node): PartOfResult => {
    if (target.nodeType !== 3) return { element: target as Element, own: target as Element, isText: false };
    const range = document.createRange();
    range.selectNodeContents(target);
    return { element: target.parentElement, own: target.parentElement && range, isText: true };
  };
  // where each box stood before it was first scrolled is kept in its own window (`__aeScrolled`): what `lists-as-nvda.ts` puts back
  const scrollKept = (scroller: Element, left: number, top: number) => {
    if (!left && !top) return false;
    const held = ((globalThis as unknown as PageWithScrolled).__aeScrolled ??= new Map());
    if (!held.has(scroller)) held.set(scroller, { left: scroller.scrollLeft, top: scroller.scrollTop });
    scroller.scrollBy({ left, top });
    return true;
  };
  return { containingBlockOf, isScroller, marginOf, partOf, scrollKept };
}

/** Scrolls what holds `target` as Chromium does for NVDA's `scrollIntoView` (NVDAObjects/IAccessible/__init__.py:1771: `IA2_SCROLL_TYPE_ANYWHERE`): the centre, on each axis that does not show it whole, and only
 * there (`ScrollToNode`, ax_platform_node_base.cc), box by box from the inner one out, each as its CSS `scroll-behavior` says (`ScrollRectToVisible`, scroll_into_view_util.cc). Where `inner` is given, `element` is a frame
 * and `inner` what is to be shown, in the frame's own window. A text node is shown by its own box (`partOf`).
 * Gives what is left to show (`left`), in this window, for the frame above, or null where no scroll above can move it, and whether a box was `moved`. Runs in the page, so it takes nothing from this file. */
function scrollAsNvda(target: Node, { inner, boxes }: { inner: Box | null; boxes: ReturnType<typeof boxTree> }): Shown {
  const root = document.scrollingElement ?? document.documentElement;
  const { containingBlockOf, isScroller, marginOf, partOf, scrollKept } = boxes;
  const { element, own, isText } = partOf(target);
  let isMoved = false;
  const length = (value: string, of: number) => (value.endsWith("%") ? (Number.parseFloat(value) / 100) * of : Number.parseFloat(value) || 0);
  const toCentre = (start: number, end: number, from: number, to: number) => {
    const shown = Math.min(end, to) - Math.max(start, from);
    const isShown = Math.abs(shown - (end - start)) < 0.02 || Math.abs(shown - (to - from)) < 0.02;
    return isShown ? 0 : (start + end - from - to) / 2;
  };
  const within = (value: number, range: number, { isBackwards }: WithinOptions) => Math.min(Math.max(value, isBackwards ? -range : 0), isBackwards ? 0 : range);

  /** What is to be shown, in this window: the element's own box, or `inner` placed where the frame's content starts. */
  const toShow = (): Box => {
    const at = own!.getBoundingClientRect();
    if (!inner) return { left: at.left, top: at.top, right: at.right, bottom: at.bottom };
    const style = getComputedStyle(element!);
    const [x, y] = [at.left + element!.clientLeft + Number.parseFloat(style.paddingLeft), at.top + element!.clientTop + Number.parseFloat(style.paddingTop)];
    return { left: x + inner.left, top: y + inner.top, right: x + inner.right, bottom: y + inner.bottom };
  };

  if (!element || !own?.getClientRects().length) return { left: null, moved: isMoved };
  let box = toShow();

  const margin = marginOf(inner ? null : containingBlockOf(element));

  /** The part of its own window that `scroller` shows. */
  const portOf = (scroller: Element, [sx, sy]: [number, number]): Box => {
    const outer = scroller.getBoundingClientRect();
    const [left, top] = scroller === root ? [0, 0] : [outer.left + scroller.clientLeft * sx, outer.top + scroller.clientTop * sy];
    return { left, top, right: left + scroller.clientWidth * sx, bottom: top + scroller.clientHeight * sy };
  };
  /** How many of the window's pixels one of `scroller`'s own is, across and down: a zoomed or scaled box's are not the window's. */
  const scaleOf = (scroller: Element): [number, number] => {
    if (scroller === root || !(scroller instanceof HTMLElement)) return [1, 1];
    const outer = scroller.getBoundingClientRect();
    // `offsetWidth` is a whole number: a box that is neither zoomed nor scaled must give 1
    const of = (shown: number, own: number) => (own && Math.abs(shown - own) > 1 ? shown / own : 1);
    return [of(outer.width, scroller.offsetWidth), of(outer.height, scroller.offsetHeight)];
  };
  const scroll = (scroller: Element) => {
    const isRoot = scroller === root;
    const [sx, sy] = scaleOf(scroller);
    const port = portOf(scroller, [sx, sy]);
    const css = getComputedStyle(isRoot ? document.documentElement : scroller);
    // the window runs as the body says (`direction` and `writing-mode` are handed up to it)
    const flow = isRoot && document.body ? getComputedStyle(document.body) : css;
    const [width, height] = [port.right - port.left, port.bottom - port.top];
    const byX = toCentre(box.left - margin.left, box.right + margin.right, port.left + length(css.scrollPaddingLeft, width / sx) * sx, port.right - length(css.scrollPaddingRight, width / sx) * sx);
    const byY = toCentre(box.top - margin.top, box.bottom + margin.bottom, port.top + length(css.scrollPaddingTop, height / sy) * sy, port.bottom - length(css.scrollPaddingBottom, height / sy) * sy);
    const isReversed = css.display.endsWith("flex") && css.flexDirection.endsWith("-reverse");
    const isXBackwards = (flow.direction === "rtl" || flow.writingMode === "vertical-rl") !== (isReversed && css.flexDirection.startsWith("row"));
    const isYBackwards = isReversed && css.flexDirection.startsWith("column");
    // where the scroll ends, worked out: a smooth one has not moved yet when the box further out is judged
    const movedX = byX && within(Math.round(scroller.scrollLeft + byX / sx), scroller.scrollWidth - scroller.clientWidth, { isBackwards: isXBackwards }) - scroller.scrollLeft;
    const movedY = byY && within(Math.round(scroller.scrollTop + byY / sy), scroller.scrollHeight - scroller.clientHeight, { isBackwards: isYBackwards }) - scroller.scrollTop;
    isMoved = scrollKept(scroller, movedX, movedY) || isMoved;
    box = { left: box.left - movedX * sx, top: box.top - movedY * sy, right: box.right - movedX * sx, bottom: box.bottom - movedY * sy };
    const clipped = { left: Math.max(box.left, port.left), top: Math.max(box.top, port.top), right: Math.min(box.right, port.right), bottom: Math.min(box.bottom, port.bottom) };
    if (clipped.right > clipped.left && clipped.bottom > clipped.top) box = clipped;
  };

  // NVDA's object is not scrolled itself: the first box is the one that holds it
  for (let held = element, at = isText ? element : containingBlockOf(held); ; held = at, at = containingBlockOf(held)) {
    if (!at || at === document.documentElement || at === root) {
      if (at || getComputedStyle(held).position !== "fixed") scroll(root);
      return { left: box, moved: isMoved };
    }
    if (isScroller(at)) scroll(at);
  }
}
