import { test, type Page } from "@playwright/test";
import { calmPage } from "./as-captured.ts";
import { startAtDocumentStart } from "./start.ts";
import { TAB_PACE_MS } from "./walk.ts";
import { openPage, REST_CAP_MS } from "./open.ts";
import { stopWatching } from "./left.ts";
import { waitForRedraw, waitForSettle, REDRAW_CAP_MS, SETTLE_CAP_MS, SCROLL_MAX_STEPS, SCROLL_PAUSE_MS, SCROLL_STEP } from "./settle.ts";

// Where a box's walk started from (A11-971). `agreement/capture_viewport.py` puts it on a page of the pages file where both passes of the fleet's records agree.
// The box's sweeps leave a page scrolled. Where its probes then pressed Tab before its walk, the walk starts where those Tabs left the page, which `agreement/earlier_probes.mjs` measures and writes as `scrollY`
// (A11-1173). Its Tab walk starts there: a header that is shown only while the page is scrolled down is walked (18627). Nothing here knows about a screen reader.
// `loadAgain`: the page is a feed, which had added results while the box swept it, and the box loaded it again before its Tab walk (screenreader-worker `walk-start-reload.ts`; A11-991).
// `reloaded`: the box loaded the page again before its Tab walk, a feed or not (A11-1149).
export type WalkStart = { scrollY: number; loadAgain?: boolean; reloaded?: boolean };

/** Whether the box walked the page as its sweeps had left it, with every strip and frame where NVDA had scrolled it: not where it loaded the page again, nor where its records do not say (A11-1149). */
export const walkedAsSwept = (walkStart?: WalkStart): boolean => walkStart !== undefined && !walkStart.reloaded;

export const SETTLE_MS = 2500;
// what a second load may take at most, which is added to the test's time (`REST_CAP_MS` for the page to come to rest, a redraw, the settling before it is calmed and after)
export const LOAD_AGAIN_CAP_MS = REST_CAP_MS + REDRAW_CAP_MS + SETTLE_CAP_MS + SETTLE_MS;

/** Where the box loaded a feed again, loads it again, waits where it is being drawn again (settle.ts), waits for it to settle and calms it, as the worker does: no scroll pass and no Escape. Gives the page that holds it (another one where the
 * browser crashed on the load). */
export async function loadAgainAsTheBoxDid(page: Page, address: string, walkStart?: WalkStart): Promise<Page> {
  if (!walkStart?.loadAgain) return page;
  const { timeout } = test.info();      // 0: none, and none is set
  if (timeout) test.setTimeout(timeout + LOAD_AGAIN_CAP_MS);
  return loadAgain(page, address);
}

/**
 * A walk that left the page leaves the keyboard in the browser's own controls, so the box loads the page again before it presses Escape and types (screenreader-worker `takeKeyboardBack`, A11-882). What the walk's focus
 * put into the page is gone there (A11-1187: a menu that a button's focus adds holds a second copy of a form, which takes the first one's ids, and so its labels). Gives the page that holds it.
 */
export async function loadAgainWhereTheWalkLeft(page: Page, address: string, { left }: { left: boolean }): Promise<Page> {
  if (!left) return page;
  console.warn(`keyboard walk of ${address}: a Tab left the page, which is loaded again before Escape and typing`);
  return loadAgain(page, address, { watch: () => {} });      // the walk's last Tab is past: what the page does now is not the walk's page going away
}

async function loadAgain(page: Page, address: string, bounds: { watch?: (page: Page) => void } = {}): Promise<Page> {
  stopWatching();      // the second load is the walk's own, and no page going away; `openPage` watches again (A11-1153)
  if (address.includes("#")) await page.goto("about:blank");      // a `goto` of the address it is at, with a fragment, stays in the same document
  const { page: loaded } = await openPage(page, address, bounds);      // a navigation, as the worker's is, and not a reload, which would put the scroll back
  await waitForRedraw(loaded);      // as after the first load: a page may empty itself and draw again (18112)
  await waitForSettle(loaded);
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

/** The scroll position of `page` once the box's earlier probes have run on it (A11-1173): from where the sweeps left it (`sweptTo`), for each probe to the document's start and its Tabs, and to the start once more, as the walk goes. */
export async function placeAfterProbes(page: Page, { sweptTo, earlierTabs }: { sweptTo: number; earlierTabs: number[] }): Promise<number> {
  await scrollToWalkStart(page, { scrollY: sweptTo });
  for (const tabs of earlierTabs) {
    await startAtDocumentStart(page);
    for (let tab = 0; tab < tabs; tab += 1) {
      await page.keyboard.press("Tab");
      await page.waitForTimeout(TAB_PACE_MS);
    }
  }
  await startAtDocumentStart(page);
  return page.evaluate(() => window.scrollY);
}
