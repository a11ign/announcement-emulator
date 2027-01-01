import type { Page } from "@playwright/test";

import { isPageClockHeld, now } from "./clock/page-clock.ts";
import type { AXNode, OnCrash, ScrollThroughOptions, WaitForSettleOptions } from "./settle.types.ts";

/**
 * The page as the fleet's walk finds it: drawn all the way down. A page that keeps its lower part out of its accessibility tree until it is scrolled near (18419: a load swept at 1.5 s of quiet read 684 nodes and 15 headings,
 * and the same page scrolled 2,103 nodes and 43; the fleet's records have 43) is read in whichever state the host's load left it in at the first quiet. So the walk scrolls the page down once, in steps of 90% of the window
 * (as the worker's `scrollPass` does, screenreader-worker `src/frozen-page.ts`), and back to the top, before the quiet that the load is swept at (A11-761). Nothing here knows about a screen reader.
 * The way back is made in the same steps (the worker jumps): a page may hide its header on a scroll down and show it on a scroll up, and judges that from each scroll event, so one jump to the top left the menu hidden for the whole walk (18540, A11-902).
 */
export const SCROLL_STEP = 0.9;
export const SCROLL_MAX_STEPS = 40;
export const SCROLL_PAUSE_MS = 250;

/**
 * A page whose script fails to take over what was sent may empty it and draw it again, and its lower half comes seconds later (18112: 8,591 elements sent, about 2,200 after it emptied, 3,700, then 9,700; 8 to 20 s with a slow CPU, A11-875).
 * A page that holds fewer than REDRAW_SHARE of the elements its own HTML was sent with is waited for, REDRAW_CAP_MS at most, and scrolled once more. Neither an element count that stands still nor `networkidle` tells this:
 * the count stands for seconds at 3,750, and `networkidle` came before the page had emptied itself. `openPage` (open.ts) leaves the number of elements sent; a page that has none is not waited for.
 */
export const REDRAW_SHARE = 0.9;
export const REDRAW_POLL_MS = 250;
export const REDRAW_CAP_MS = 30_000;
export const sentElements = new WeakMap<Page, number>();

/** Scrolls the page down and back to the top, and where it then holds less than it was sent with, waits for it to be drawn again and scrolls it once more. Gives the number of steps made. */
export async function scrollThrough(page: Page, { redrawCapMs = REDRAW_CAP_MS }: ScrollThroughOptions = {}): Promise<number> {
  const steps = await scrollPass(page);
  return (await waitForRedraw(page, redrawCapMs)) ? steps + (await scrollPass(page)) : steps;
}

/** Waits while the page holds fewer elements than it was sent with (by REDRAW_SHARE), `capMs` at most. Gives whether it waited at all. */
export async function waitForRedraw(page: Page, capMs: number = REDRAW_CAP_MS): Promise<boolean> {
  const sent = sentElements.get(page);
  if (sent === undefined) return false;
  const isShort = async () => (await page.evaluate(() => document.getElementsByTagName("*").length)) < sent * REDRAW_SHARE;
  if (!(await isShort())) return false;
  const deadline = now(page) + capMs;
  while (now(page) < deadline && (await isShort())) await page.waitForTimeout(REDRAW_POLL_MS);
  return true;
}

/** Scrolls down in steps until the bottom is reached and the page has not grown since the step before (or at the step cap), then back to the top in steps. Gives the number of steps made on the way down. */
async function scrollPass(page: Page): Promise<number> {
  let steps = 0;
  let lastHeight = -1;
  while (steps < SCROLL_MAX_STEPS) {
    const where = await page.evaluate((step) => {
      const scroller = document.scrollingElement ?? document.documentElement;
      const to = Math.min(scroller.scrollTop + Math.max(1, Math.floor(window.innerHeight * step)), Math.max(0, scroller.scrollHeight - window.innerHeight));
      window.scrollTo(0, to);
      return { atBottom: to >= scroller.scrollHeight - window.innerHeight, height: scroller.scrollHeight };
    }, SCROLL_STEP);
    steps += 1;
    await page.waitForTimeout(SCROLL_PAUSE_MS);
    if (where.atBottom && where.height === lastHeight) break;
    lastHeight = where.height;
  }
  await scrollBack(page);
  return steps;
}

/** Scrolls up in steps, then once halfway up what is left, and then to 0: a page one step long is otherwise left in one jump. After `SCROLL_MAX_STEPS` (a page taller than the cap, or one that moved itself) it goes to 0 from where it is.
 * A scroll in the page gives back no value: a scroll's is a promise that a drawn frame settles, and where the walk draws the frames none is drawn while it is waited for. */
async function scrollBack(page: Page): Promise<void> {
  for (let steps = 0; steps < SCROLL_MAX_STEPS; steps += 1) {
    const wasHalfway = await page.evaluate((step) => {
      const scroller = document.scrollingElement ?? document.documentElement;
      const size = Math.max(1, Math.floor(window.innerHeight * step));
      const isWithinStep = scroller.scrollTop <= size;
      window.scrollTo(0, isWithinStep ? Math.floor(scroller.scrollTop / 2) : scroller.scrollTop - size);
      return isWithinStep;
    }, SCROLL_STEP);
    await page.waitForTimeout(SCROLL_PAUSE_MS);
    if (wasHalfway) break;
  }
  await page.evaluate((isHeld) => {
    const scrolled: unknown = window.scrollTo(0, 0);
    return isHeld ? null : scrolled;
  }, isPageClockHeld);
}

/**
 * What the worker waits for before it calms the page (screenreader-worker `capture-setup.ts` `waitForPageToSettle`, read at adea7a1; ADR 0045: not imported): two reads of the accessibility tree SETTLE_POLL_MS apart that
 * count the same headings, links, graphics and landmarks. SETTLE_CAP_MS is only the last guard: a page that reaches it is read as it stands, and that is said in the run's output.
 */
export const SETTLE_POLL_MS = 400;
export const SETTLE_CAP_MS = 6000;

/** The roles the worker's census counts for each of the four (`browser-session.ts` `ROLE_BUCKET`). */
const LANDMARKS = ["main", "navigation", "banner", "contentinfo", "complementary", "search", "form", "region"];
const COUNTED = new Map([["heading", 0], ["link", 1], ["image", 2], ["img", 2], ["graphics-document", 2], ...LANDMARKS.map((role) => [role, 3] as const)]);

/** Waits until the page has stopped changing, `capMs` at most. A read that fails is not a reading. Gives whether it settled. */
export async function waitForSettle(page: Page, { capMs = SETTLE_CAP_MS }: WaitForSettleOptions = {}): Promise<boolean> {
  const session = await page.context().newCDPSession(page);
  // a crashed page's CDP session answers neither a read nor its detach (Playwright 1.66.1, A11-1181): the crash ends the read, and the detach is not waited for
  let onCrash!: OnCrash;
  const crashed = new Promise<never>((_, reject) => { onCrash = () => reject(new Error(`waitForSettle: ${page.url()} crashed`)); });
  crashed.catch(() => {});      // a crash between two reads is the next call's to report
  page.once("crash", onCrash);
  const read = () => Promise.race([session.send("Accessibility.getFullAXTree").then(({ nodes }) => censusShape(nodes), () => null), crashed]);
  const deadline = now(page) + capMs;
  let previous: string | null = null;
  try {
    while (now(page) < deadline) {
      const shape = await read();
      if (shape !== null && shape === previous) return true;
      previous = shape;
      await page.waitForTimeout(SETTLE_POLL_MS);
    }
  } finally {
    page.off("crash", onCrash);
    session.detach().catch(() => {});
  }
  console.warn(`waitForSettle: ${page.url()} did not settle in ${capMs} ms, and is read as it is`);
  return false;
}

/** `headings/links/graphics/landmarks` of a tree, counted as the worker does (`classifyAXNode`): no ignored node, no generated one, and no region without a name. */
export function censusShape(nodes: AXNode[]): string {
  const counts = [0, 0, 0, 0];
  for (const node of nodes) {
    const role = String(node.role?.value ?? "").toLowerCase();
    const bucket = COUNTED.get(role);
    if (bucket === undefined || node.ignored || node.backendDOMNodeId === undefined) continue;
    if (role !== "region" || String(node.name?.value ?? "").trim()) counts[bucket] += 1;
  }
  return counts.join("/");
}
