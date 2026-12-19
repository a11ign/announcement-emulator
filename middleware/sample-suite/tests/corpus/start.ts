import type { Page } from "@playwright/test";

/**
 * Puts the walk's first Tab at the start of the document, as the fleet's walk does (screenreader-worker `resetFocusToDocumentStart`; A11-718, a deliberate change of the measure, Owner 2026-12-19).
 * The fleet only blurs, and NVDA's `Control+Home` caret supplies the start. A test has no caret, and in Chromium a blur empties `document.activeElement` but leaves the sequential focus navigation starting point
 * where the focus was (A11-638), so a page whose editor takes the focus on load (jsfiddle.net) is walked from inside the editor. So the test moves the starting point itself: it focuses a `tabindex="-1"` element placed
 * first in the body, which makes that the starting point, and removes it, so that the walk and the tree read the page's own DOM. The element is out of the layout and out of the tab order, and the scroll is left alone. The page does hear it: a mutation of the body and a `focusin` and `focus` on the element, and no `blur` of its own when it goes. It lives in this file, not in walk.ts, so that the exam's old-walk project (agreement/production_exam.sh), which swaps in the walk of before #103, still has it.
 */
export async function startAtDocumentStart(page: Page): Promise<void> {
  await page.evaluate(() => {
    (document.activeElement as HTMLElement | null)?.blur();
    const body = document.body;
    if (!body) return; // a document with no body (an SVG image, say) has no tab order to start
    const start = document.createElement("span");
    start.tabIndex = -1;
    start.style.cssText = "position:absolute;width:0;height:0;overflow:hidden";
    body.prepend(start);
    start.focus({ preventScroll: true });
    start.remove();
  });
}
