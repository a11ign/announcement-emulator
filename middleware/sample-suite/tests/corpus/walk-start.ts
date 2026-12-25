import type { Page } from "@playwright/test";
import { SCROLL_PAUSE_MS, SCROLL_STEP } from "./settle.ts";

// Where a box's walk started from (A11-971). `agreement/capture_viewport.py` puts it on a page of the pages file where both passes of the fleet's records agree.
// The box's sweeps leave a page scrolled, and its Tab walk starts there: a header that is shown only while the page is scrolled down is walked (18627). Nothing here knows about a screen reader.
export type WalkStart = { scrollY: number };

/** Scrolls down to where the box's walk started, in steps, as the scroll pass does: a page may judge a scroll from each event of it. A page too short for the place is left at its end; one that carries none is left as it is. */
export async function scrollToWalkStart(page: Page, walkStart?: WalkStart): Promise<void> {
  const target = walkStart?.scrollY ?? 0;
  let at = 0;
  while (at < target) {
    at = await page.evaluate(({ to, step }) => {
      const doc = document.scrollingElement ?? document.documentElement;
      const next = Math.min(to, doc.scrollTop + Math.max(1, Math.floor(window.innerHeight * step)));
      window.scrollTo(0, next);
      return next >= doc.scrollHeight - window.innerHeight ? to : next;
    }, { to: target, step: SCROLL_STEP });
    await page.waitForTimeout(SCROLL_PAUSE_MS);
  }
}
