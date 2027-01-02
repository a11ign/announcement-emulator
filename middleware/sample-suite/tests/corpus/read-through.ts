import type { Page } from "@playwright/test";

import { hasRepeatingTimer } from "./turning.ts";

/**
 * The page as NVDA leaves it for its sweeps, after its read-through (A11-935). The fleet's read-through goes over every line, and the browser brings each into view, so a strip that scrolls sideways (a carousel) has moved
 * by the time the element lists are read. A page may stop its turning when that happens (18170: its "Pause carousel" is "Play carousel" from then on). The walk reads only by key presses that the page sees, so it moves the
 * strips itself: a box that scrolls sideways, and not down, and whose edge cuts something a reader reads, is moved on by one view (a small move would be snapped back). A box whose edge cuts nothing shows whole what
 * it shows, as a slideshow of one slide at a time does, and is left alone (18114's, which the boxes did not move). It is not put back, as the boxes did not put it back. Nothing is pressed or focused, and the
 * page is not scrolled. A strip is moved only on a page that turns, one with a live repeating timer (turning.ts `watchTimers`): the move is there to stop the turning. On 18685, a page at rest, the boxes' video strip was
 * where the page put it, and our move left it on another view than they read (A11-972; 18662 has a strip each way, results/dev-loop/a11-972/closing.md). Only a box the reader of the page can scroll is moved (`auto` or `scroll`): a page's wrapper that clips what is drawn past its side (`hidden`) is left where it is.
 * Nothing here knows about a screen reader, a site or a carousel library.
 * It stands in for the read-through for the default lists alone: where it moved a strip, the reading of the live page is of a load of its own (corpus.spec.ts, A11-1267).
 */
export const MAX_STRIPS = 20;
export const MAX_PIECES = 100;      // of one strip: what its edge cuts is looked for among these, in document order
export const STRIP_PAUSE_MS = 250;      // the page hears the scroll, and draws what it showed, before the walk goes on

/** On a page that turns, moves on by one view each strip whose edge cuts something a reader reads, in document order; a page with no repeating timer is left as it is. Gives the number of strips that moved. */
export async function readThrough(page: Page): Promise<number> {
  if (!(await hasRepeatingTimer(page))) return 0;
  const moved = await page.evaluate(({ maxStrips, maxPieces }) => {
    const overflows = (value: string) => value === "auto" || value === "scroll";
    const holdsMoreSidewaysOnly = (box: Element) => box.scrollWidth > box.clientWidth + 1 && box.scrollHeight <= box.clientHeight + 1;
    const isStrip = (box: Element) => holdsMoreSidewaysOnly(box) && overflows(getComputedStyle(box).overflowX);
    const isRead = (element: Element) => element.closest("[inert], [aria-hidden='true']") === null && element.checkVisibility({ visibilityProperty: true }) && element.getClientRects().length > 0;
    // a piece is what has text of its own, or is drawn or operated as one thing
    const isPiece = (element: Element) => element.matches("img, svg, video, canvas, input, select, textarea, button") || [...element.childNodes].some((node) => node.nodeType === Node.TEXT_NODE && node.textContent!.trim() !== "");
    // a strip read from the right holds what is next on its left
    const onward = (box: Element) => (getComputedStyle(box).direction === "rtl" ? -1 : 1);
    const cutsAPiece = (box: Element) => {
      const bounds = box.getBoundingClientRect();
      const edge = onward(box) === 1 ? bounds.left + box.clientLeft + box.clientWidth : bounds.left + box.clientLeft;
      const pieces = [...box.querySelectorAll("*")].filter((element) => isPiece(element) && isRead(element)).slice(0, maxPieces);
      return pieces.some((piece) => piece.getBoundingClientRect().left < edge - 1 && piece.getBoundingClientRect().right > edge + 1);
    };
    let count = 0;
    for (const strip of [...document.querySelectorAll("body *")].filter((box) => isStrip(box) && isRead(box) && cutsAPiece(box)).slice(0, maxStrips)) {
      const was = strip.scrollLeft;
      strip.scrollBy({ left: onward(strip) * strip.clientWidth, behavior: "instant" });
      if (strip.scrollLeft !== was) count += 1;
    }
    return count;
  }, { maxStrips: MAX_STRIPS, maxPieces: MAX_PIECES });
  if (moved > 0) await page.waitForTimeout(STRIP_PAUSE_MS);
  return moved;
}
