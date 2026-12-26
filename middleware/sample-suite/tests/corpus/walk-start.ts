import type { Page } from "@playwright/test";
import { calmPage } from "./as-captured.ts";
import { openPage } from "./open.ts";
import { waitForRedraw, SCROLL_MAX_STEPS, SCROLL_PAUSE_MS, SCROLL_STEP } from "./settle.ts";

// Where a box's walk started from (A11-971). `agreement/capture_viewport.py` puts it on a page of the pages file where both passes of the fleet's records agree.
// The box's sweeps leave a page scrolled, and its Tab walk starts there: a header that is shown only while the page is scrolled down is walked (18627). Nothing here knows about a screen reader.
// `loadAgain`: the page is a feed, which had added results while the box swept it, and the box loaded it again before its Tab walk (screenreader-worker `walk-start-reload.ts`; A11-991).
export type WalkStart = { scrollY: number; loadAgain?: boolean };

export const SETTLE_MS = 2500;

/** Where the box loaded a feed again, loads it again, waits where it is being drawn again (settle.ts) and calms it, as the worker does: no scroll pass and no Escape. Gives the page that holds it (another one where the
 * browser crashed on the load). */
export async function loadAgainAsTheBoxDid(page: Page, address: string, walkStart?: WalkStart): Promise<Page> {
  if (!walkStart?.loadAgain) return page;
  const { page: loaded } = await openPage(page, address);      // a navigation, as the worker's is, and not a reload, which would put the scroll back
  await waitForRedraw(loaded);      // as after the first load: a page may empty itself and draw again (18112)
  await calmPage(loaded);
  await loaded.waitForTimeout(SETTLE_MS);
  return loaded;
}

/** Scrolls down to where the box's walk started, in steps, as the scroll pass does: a page may judge a scroll from each event of it. A page that will not move further (too short, or one that puts itself back) is left
 * where it is, as is one that carries no place. */
export async function scrollToWalkStart(page: Page, walkStart?: WalkStart): Promise<void> {
  const target = walkStart?.scrollY ?? 0;
  let at = 0;
  for (let steps = 0; steps < SCROLL_MAX_STEPS && at < target; steps += 1) {
    const reached = await page.evaluate(({ to, step }) => {
      window.scrollTo(0, Math.min(to, window.scrollY + Math.max(1, Math.floor(window.innerHeight * step))));
      return window.scrollY;
    }, { to: target, step: SCROLL_STEP });
    await page.waitForTimeout(SCROLL_PAUSE_MS);
    if (reached <= at) break;
    at = reached;
  }
}
