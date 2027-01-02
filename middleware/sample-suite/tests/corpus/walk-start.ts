import { type Page, test } from "@playwright/test";

import { asCaptured, calmPage } from "./as-captured.ts";
import { during } from "./clock/page-clock.ts";
import { stopWatching } from "./left.ts";
import { openPage, REST_CAP_MS } from "./open.ts";
import { REDRAW_CAP_MS, SCROLL_MAX_STEPS, SCROLL_PAUSE_MS, SCROLL_STEP, scrollThrough, SETTLE_CAP_MS, waitForRedraw, waitForSettle } from "./settle.ts";
import { startAtDocumentStart } from "./start.ts";
import { TAB_PACE_MS } from "./walk.ts";
import type { PlaceAfterProbesOptions, SecondLoad, SecondLoadBounds, WalkStart } from "./walk-start.types.ts";

/** Whether the box walked the page as its sweeps had left it, with every strip and frame where NVDA had scrolled it: not where it loaded the page again, nor where its records do not say (A11-1149). */
export const walkedAsSwept = (walkStart?: WalkStart): boolean => walkStart !== undefined && !walkStart.reloaded;

export const SETTLE_MS = 2500;
/** what a second load may take at most, which is added to the test's time (`REST_CAP_MS` for the page to come to rest, a redraw, the settling before it is calmed and after) */
export const LOAD_AGAIN_CAP_MS = REST_CAP_MS + REDRAW_CAP_MS + SETTLE_CAP_MS + SETTLE_MS;

/** Where the box loaded the page again, loads it again, waits where it is being drawn again (settle.ts), waits for it to settle and calms it, as the worker does: no scroll pass and no Escape. Gives the page that holds it (another one where the
 * browser crashed on the load). */
export async function loadAgainAsTheBoxDid(page: Page, address: string, walkStart?: SecondLoad): Promise<Page> {
  if (!walkStart?.loadAgain) return page;
  const { timeout } = test.info();      // 0: none, and none is set
  if (timeout) test.setTimeout(timeout + LOAD_AGAIN_CAP_MS);
  return loadAgain(page, address, { settleMs: walkStart.settleMs ?? SETTLE_MS });
}

/**
 * Loads `address` again in `page` for the reading of the live page (A11-1267), and does to it what was done to the first load (as-captured.ts, and the scroll through it): nothing has moved its strips, as nothing had on the box when its read-through began.
 * Gives the page that holds it. The caller waits for the age at which the box began.
 */
export async function loadAgainForTheReadThrough(page: Page, address: string): Promise<Page> {
  const { timeout } = test.info();
  if (timeout) test.setTimeout(timeout + LOAD_AGAIN_CAP_MS);
  const loaded = await loadAgain(page, address, { settleMs: 0 });
  await asCaptured(loaded);
  await scrollThrough(loaded);
  return loaded;
}

/**
 * A walk that left the page leaves the keyboard in the browser's own controls, so the box loads the page again before it presses Escape and types (screenreader-worker `takeKeyboardBack`, A11-882). What the walk's focus
 * put into the page is gone there (A11-1187: a menu that a button's focus adds holds a second copy of a form, which takes the first one's ids, and so its labels). Loads `address` again in `page` and gives the page that holds it.
 * No watch of the page is started: the walk's last Tab is past, so what the page does now is not the walk's page going away.
 * A paced walk (moments.ts) loads it also where the box did for another reason, which `why` says; `settleMs` is the wait after the load.
 */
export async function loadAgainWhereTheWalkLeft(page: Page, address: string, { why = "a Tab left the page", settleMs = SETTLE_MS } = {}): Promise<Page> {
  console.warn(`keyboard walk of ${address}: ${why}, which is loaded again before Escape and typing`);
  return loadAgain(page, address, { watch: () => {}, settleMs });
}

/** Loads `address` in `page` again, with `bounds` for `openPage` and the `settleMs` it then waits, and attaches how many opens it took where that was more than one, so that the report names the page (agreement/own_page.py, A11-1191). */
async function loadAgain(page: Page, address: string, { settleMs, ...bounds }: SecondLoadBounds): Promise<Page> {
  stopWatching();      // the second load is the walk's own, and no page going away; `openPage` watches again (A11-1153)
  if (address.includes("#")) await during(page, page.goto("about:blank"));      // a `goto` of the address it is at, with a fragment, stays in the same document
  const { page: loaded, opens } = await openPage(page, address, { ...bounds, hasBeenRead: true });      // a navigation, as the worker's is, and not a reload, which would put the scroll back
  if (opens > 1) await test.info().attach("test-opens.json", { body: JSON.stringify({ opens }), contentType: "application/json" });
  await waitForRedraw(loaded);      // as after the first load: a page may empty itself and draw again (18112)
  await waitForSettle(loaded);
  await calmPage(loaded);
  await loaded.waitForTimeout(settleMs);
  return loaded;
}

/** The scroll position of `page` once the box's earlier probes have run on it (A11-1173): from where the sweeps left it (`sweptTo`), for each probe to the document's start and its Tabs, and to the start once more, as the walk goes. */
export async function placeAfterProbes(page: Page, { sweptTo, earlierTabs }: PlaceAfterProbesOptions): Promise<number> {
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
