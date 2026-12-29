import type { ElementHandle } from "@playwright/test";

// NVDA scrolls what its caret lands on into view before it focuses it (browseMode.py:1973, then :1985), and a script's `focus()` does not scroll as that does: it takes a partly hidden field to the nearest edge, and not
// at all sideways (element.cc:9219). So the walk scrolls its field as Chromium does for NVDA, box by box (A11-1123).

type Box = { left: number; top: number; right: number; bottom: number };

/** How the boxes of a document hold one another, for `scrollAsNvda`. Runs in the page, so it takes nothing from this file. */
function boxTree() {
  const root = document.scrollingElement ?? document.documentElement;
  // only a shadow root has a `host`: `document.host` is whatever element a page has named `host`
  const parentOf = (of: Element): Element | null => {
    const at = of.getRootNode();
    return of.assignedSlot ?? of.parentElement ?? (at instanceof ShadowRoot ? at.host : null);
  };
  const holdsFixed = (of: Element) => {
    const style = getComputedStyle(of);
    return [style.transform, style.translate, style.rotate, style.scale, style.perspective, style.filter, style.backdropFilter].some((value) => value !== "none")
      || /paint|layout|strict|content/.test(style.contain) || /transform|translate|rotate|scale|perspective|filter/.test(style.willChange);
  };
  const containingBlockOf = (of: Element): Element | null => {
    const position = getComputedStyle(of).position;
    // what is in the top layer is held by the window, whatever is around it in the document
    if (of.matches(":modal, :popover-open")) return position === "fixed" ? null : document.documentElement;
    let at = parentOf(of);
    if (position === "absolute") while (at && at !== document.documentElement && getComputedStyle(at).position === "static" && !holdsFixed(at)) at = parentOf(at);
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
    const [top, right, bottom, left] = [style?.scrollMarginTop, style?.scrollMarginRight, style?.scrollMarginBottom, style?.scrollMarginLeft].map((value) => parseFloat(value ?? "0")) as [number, number, number, number];
    return { left, top, right, bottom };
  };
  return { containingBlockOf, isScroller, marginOf };
}

/** Scrolls what holds `element` as Chromium does for NVDA's `scrollIntoView` (NVDAObjects/IAccessible/__init__.py:1771: `IA2_SCROLL_TYPE_ANYWHERE`): the centre, on each axis that does not show it whole, and only
 * there (`ScrollToNode`, ax_platform_node_base.cc), box by box from the inner one out, each as its CSS `scroll-behavior` says (`ScrollRectToVisible`, scroll_into_view_util.cc). Where `inner` is given, `element` is a frame
 * and `inner` what is to be shown, in the frame's own window. Gives what is left to show, in this window, for the frame above, or null where no scroll above can move it. Runs in the page, so it takes nothing from this file. */
function scrollAsNvda(element: Element, { inner, boxes }: { inner: Box | null; boxes: ReturnType<typeof boxTree> }): Box | null {
  const root = document.scrollingElement ?? document.documentElement;
  const { containingBlockOf, isScroller, marginOf } = boxes;
  const length = (value: string, of: number) => (value.endsWith("%") ? (parseFloat(value) / 100) * of : parseFloat(value) || 0);
  const toCentre = (start: number, end: number, from: number, to: number) => {
    const shown = Math.min(end, to) - Math.max(start, from);
    const isShown = Math.abs(shown - (end - start)) < 0.02 || Math.abs(shown - (to - from)) < 0.02;
    return isShown ? 0 : (start + end - from - to) / 2;
  };
  const within = (value: number, range: number, isBackwards: boolean) => Math.min(Math.max(value, isBackwards ? -range : 0), isBackwards ? 0 : range);

  /** What is to be shown, in this window: the element's own box, or `inner` placed where the frame's content starts. */
  const toShow = (): Box => {
    const own = element.getBoundingClientRect();
    if (!inner) return { left: own.left, top: own.top, right: own.right, bottom: own.bottom };
    const style = getComputedStyle(element);
    const [x, y] = [own.left + element.clientLeft + parseFloat(style.paddingLeft), own.top + element.clientTop + parseFloat(style.paddingTop)];
    return { left: x + inner.left, top: y + inner.top, right: x + inner.right, bottom: y + inner.bottom };
  };

  if (!element.getClientRects().length) return null;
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
    const xBackwards = (flow.direction === "rtl" || flow.writingMode === "vertical-rl") !== (isReversed && css.flexDirection.startsWith("row"));
    const yBackwards = isReversed && css.flexDirection.startsWith("column");
    // where the scroll ends, worked out: a smooth one has not moved yet when the box further out is judged
    const movedX = byX && within(Math.round(scroller.scrollLeft + byX / sx), scroller.scrollWidth - scroller.clientWidth, xBackwards) - scroller.scrollLeft;
    const movedY = byY && within(Math.round(scroller.scrollTop + byY / sy), scroller.scrollHeight - scroller.clientHeight, yBackwards) - scroller.scrollTop;
    if (movedX || movedY) scroller.scrollBy({ left: movedX, top: movedY });
    box = { left: box.left - movedX * sx, top: box.top - movedY * sy, right: box.right - movedX * sx, bottom: box.bottom - movedY * sy };
    const clipped = { left: Math.max(box.left, port.left), top: Math.max(box.top, port.top), right: Math.min(box.right, port.right), bottom: Math.min(box.bottom, port.bottom) };
    if (clipped.right > clipped.left && clipped.bottom > clipped.top) box = clipped;
  };

  // NVDA's object is not scrolled itself: the first box is the one that holds it
  for (let held = element, at = containingBlockOf(held); ; held = at, at = containingBlockOf(held)) {
    if (!at || at === document.documentElement || at === root) {
      if (!at && getComputedStyle(held).position === "fixed") return box;
      scroll(root);
      return box;
    }
    if (isScroller(at)) scroll(at);
  }
}

/** Scrolls to `field` as NVDA does to what it lands on, before it focuses it (browseMode.py:1973, then :1985), through every frame that holds it. */
export async function scrollToAsNvda(field: ElementHandle<Element>): Promise<void> {
  let element = field;
  let frame = (await element.ownerFrame())!;
  let inner: Box | null = null;
  for (;;) {
    const boxes = await frame.evaluateHandle(boxTree);
    inner = await element.evaluate(scrollAsNvda, { inner, boxes });
    await boxes.dispose();
    const parent = frame.parentFrame();
    if (!inner || !parent) return;
    element = (await frame.frameElement()) as ElementHandle<Element>;
    frame = parent;
  }
}
