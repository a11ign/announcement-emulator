import type { Page } from "@playwright/test";

// The page as the fleet's walk finds it: drawn all the way down. A page that keeps its lower part out of its accessibility tree until it is scrolled near (18419: a load swept at 1.5 s of quiet read 684 nodes and 15 headings,
// and the same page scrolled 2,103 nodes and 43; the fleet's records have 43) is read in whichever state the host's load left it in at the first quiet. So the walk scrolls the page down once, in steps of 90% of the window
// (as the worker's `scrollPass` does, screenreader-worker `src/frozen-page.ts`), and back to the top, before the quiet that the load is swept at (A11-761). Nothing here knows about a screen reader.
export const SCROLL_STEP = 0.9;
export const SCROLL_MAX_STEPS = 40;
export const SCROLL_PAUSE_MS = 250;

/** Scrolls down in steps until the bottom is reached and the page has not grown since the step before (or at the step cap), then back to the top. Gives the number of steps made. */
export async function scrollThrough(page: Page): Promise<number> {
  let steps = 0;
  let lastHeight = -1;
  while (steps < SCROLL_MAX_STEPS) {
    const where = await page.evaluate((step) => {
      const doc = document.scrollingElement ?? document.documentElement;
      const to = Math.min(doc.scrollTop + Math.max(1, Math.floor(window.innerHeight * step)), Math.max(0, doc.scrollHeight - window.innerHeight));
      window.scrollTo(0, to);
      return { atBottom: to >= doc.scrollHeight - window.innerHeight, height: doc.scrollHeight };
    }, SCROLL_STEP);
    steps += 1;
    await page.waitForTimeout(SCROLL_PAUSE_MS);
    if (where.atBottom && where.height === lastHeight) break;
    lastHeight = where.height;
  }
  await page.evaluate(() => window.scrollTo(0, 0));
  return steps;
}
