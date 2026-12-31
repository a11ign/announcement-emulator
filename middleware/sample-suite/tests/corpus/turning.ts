import { now } from "./page-clock.ts";
import type { BrowserContext, Page } from "@playwright/test";

// A page that turns (a slider, a banner that rotates) is read where it comes to rest (A11-935). The fleet's sweeps begin some time after the page was served (the median of the boxes' first sweep is 61 s), by which a
// slider that stops after a round has stopped (18153: every 6 s, at rest on its second slide from 30 s). A test walks it seconds after the load. So the walk waits, where the page has a timer that repeats: until
// those timers are cleared, or until one document has shown the same thing for twice the longest period (a page that loads itself again is another document, however alike it looks: A11-1063), and at most until TURNING_CAP_MS after the load. A page with no such timer is not waited for.
// A repeating timer is a `setInterval`, or a `setTimeout` whose callback arms one of the same delay: a chain is known from its first turn, so one that has not turned yet when the walk asks is not waited for.
// Nothing here knows about a screen reader, a site or a slider library.
export const MIN_PERIOD_MS = 1000;
export const MAX_PERIOD_MS = 30_000;
export const TURNING_CAP_MS = 60_000;
export const TURNING_POLL_MS = 500;
const TIMERS = "a11yRepeatingTimers";

type Timer = "setInterval" | "setTimeout" | "clearInterval" | "clearTimeout";
type Call = (...passed: unknown[]) => unknown;
type Noting = Record<symbol, (() => number[]) | undefined>;      // the window, as `watchTimers` leaves it

/** Has every page of the context note its live repeating timers. Before the page is opened; the page's own calls do what they did (each is passed on, through a `Proxy` that reads as the function it stands for). */
export async function watchTimers(context: BrowserContext): Promise<void> {
  await context.addInitScript(({ name, min, max }) => {
    const live = new Map<number, number>();      // timer id -> period
    let turning: number | undefined;      // the delay of the timeout whose callback is running
    const inRange = (delay: number) => delay >= min && delay <= max;
    const wrap = (of: Timer, apply: (target: Call, self: unknown, args: unknown[]) => unknown) => {
      (window as unknown as Record<Timer, Call>)[of] = new Proxy(window[of] as unknown as Call, { apply });
    };
    wrap("setInterval", (target, self, args) => {
      const id = Reflect.apply(target, self, args) as number;
      if (inRange(Number(args[1]))) live.set(id, Number(args[1]));
      return id;
    });
    wrap("setTimeout", (target, self, args) => {
      const [callback, delay] = [args[0], Number(args[1]) || 0];
      if (typeof callback !== "function" || !inRange(delay)) return Reflect.apply(target, self, args);
      let id = 0;
      const turn = function (this: unknown, ...passed: unknown[]) {
        live.delete(id);      // it turns on only by arming another
        const outer = turning;
        turning = delay;
        try { return Reflect.apply(callback, this, passed); } finally { turning = outer; }
      };
      id = Reflect.apply(target, self, [turn, ...args.slice(1)]) as number;
      if (turning === delay) live.set(id, delay);
      return id;
    });
    // the two clear one list of ids, so either ends either
    for (const clear of ["clearInterval", "clearTimeout"] as const) wrap(clear, (target, self, args) => { live.delete(Number(args[0])); return Reflect.apply(target, self, args); });
    Object.defineProperty(window, Symbol.for(name), { value: () => [...live.values()] });
  }, { name: TIMERS, min: MIN_PERIOD_MS, max: MAX_PERIOD_MS });
}

/** Whether the page has a live repeating timer now, as `watchTimers` noted it. False where the context was not watched. */
export async function hasRepeatingTimer(page: Page): Promise<boolean> {
  return page.evaluate((name) => ((window as unknown as Noting)[Symbol.for(name)]?.() ?? []).length > 0, TIMERS);
}

export type Turning = { waitedMs: number; capped: boolean };

/** Waits while the page turns, to `capMs` after its load at most, and never longer than `capMs` (a page that loads itself again starts its clock again). Gives how long it waited, and whether the page was still turning
 * at the cap, which is also said in the run's output. */
export async function waitForTurning(page: Page, { capMs = TURNING_CAP_MS }: { capMs?: number } = {}): Promise<Turning> {
  const began = now(page);
  let shown = "";
  let origin: number | undefined;      // the document the last look met
  let changed = began;
  for (;;) {
    const seen = await page.evaluate(look, TIMERS).catch((error: Error) => {
      if (/context was destroyed/.test(error.message)) return { periods: [MIN_PERIOD_MS], parsing: false, origin: undefined, sinceLoadMs: 0, shown: "" };      // the page is loading again
      throw error;
    });
    const waitedMs = now(page) - began;
    // a document still being parsed may have its timer yet to set (a page that has just loaded itself again): it is looked at again
    const noTimers = seen.periods.length === 0;
    if (noTimers && !seen.parsing) return { waitedMs, capped: false };
    const another = seen.origin === undefined || seen.origin !== origin;      // no document met is not the same one twice
    if (noTimers || another || seen.shown !== shown) [shown, origin, changed] = [seen.shown, seen.origin, now(page)];
    else if (now(page) - changed >= 2 * Math.max(...seen.periods)) return { waitedMs, capped: false };
    if (seen.sinceLoadMs >= capMs || waitedMs >= capMs) {
      console.warn(`waitForTurning: ${page.url()} was still turning ${capMs} ms after its load, and is read as it is`);
      return { waitedMs, capped: true };
    }
    await page.waitForTimeout(Math.min(TURNING_POLL_MS, capMs - Math.max(seen.sinceLoadMs, waitedMs)));
  }
}

/** In the page: its live repeating periods, which document it is (when it was opened) and how long ago that was, and what it shows: each visible piece with text of its own, or picture, and where it is in the document. */
function look(name: string): { periods: number[]; parsing: boolean; origin: number | undefined; sinceLoadMs: number; shown: string } {
  const periods: number[] = (window as unknown as Noting)[Symbol.for(name)]?.() ?? [];
  const parsing = document.readyState === "loading";
  const origin = performance.timeOrigin;      // another for each load, and the same after `history.pushState`
  const sinceLoadMs = performance.now();
  if (periods.length === 0) return { periods, parsing, origin, sinceLoadMs, shown: "" };
  const shown: string[] = [];
  for (const el of document.querySelectorAll("body *")) {
    const text = [...el.childNodes].filter((node) => node.nodeType === Node.TEXT_NODE).map((node) => node.textContent!.trim()).join("");
    const picture = el instanceof HTMLImageElement ? el.currentSrc : "";
    if (!(text || picture) || !el.checkVisibility({ visibilityProperty: true, opacityProperty: true })) continue;
    const at = el.getBoundingClientRect();
    shown.push(`${Math.round(at.left + window.scrollX)},${Math.round(at.top + window.scrollY)} ${text}${picture}`);
  }
  return { periods, parsing, origin, sinceLoadMs, shown: shown.join("\n") };
}
