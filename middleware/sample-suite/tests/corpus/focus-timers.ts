import type { BrowserContext, Page } from "@playwright/test";

// The one-shot timers a page has set since the last key, for an agreement run's reading (runtime/page_script.py `sample`, A11-1128): a page may set one as it takes the focus, and only then move what has the focus
// (18663's slider starts 250 ms after it). The reading waits for those timers where an agreement run notes them; a team's own run notes none. A timer that repeats is not noted (a `setInterval`, or a timeout set by
// the callback of one with the same delay, as ./turning.ts has it), or a page that polls would hold every stop to the reading's limit. Nothing here knows about a screen reader, a site or a slider library.
const NOTES = "a11yFocusTimers";      // page_script.py reads the same name

type Timer = "setTimeout" | "clearTimeout" | "clearInterval";
type Call = (...passed: unknown[]) => unknown;

/** Has every page note its one-shot timers since its last key. Before the page is opened; the page's own calls do what they did (each is passed on, through a `Proxy` that reads as the function it stands for).
 * A string given in place of a callback is passed on and not noted. */
export async function noteFocusTimers(context: BrowserContext | Page): Promise<void> {
  await context.addInitScript((name) => {
    const clock = performance.now.bind(performance);
    const unnoted = window.setTimeout.bind(window);      // for the listener's own timers, which no page waits for
    const due = new Map<number, number>();      // timer id -> when it is to run
    let ranAt = -Infinity;
    let running: number | undefined;      // the delay of the timeout whose callback is running
    const wrap = (of: Timer, apply: (target: Call, self: unknown, args: unknown[]) => unknown) => {
      (window as unknown as Record<Timer, Call>)[of] = new Proxy(window[of] as unknown as Call, { apply });
    };
    wrap("setTimeout", (target, self, args) => {
      const callback = args[0];
      if (typeof callback !== "function") return Reflect.apply(target, self, args);
      const delay = Math.max(0, Number(args[1]) || 0);
      const repeats = running === delay;
      let id = 0;
      const run = function (this: unknown, ...passed: unknown[]) {
        if (due.delete(id)) ranAt = clock();      // one set before the last key is no longer held, and says nothing
        const outer = running;
        running = delay;
        try { return Reflect.apply(callback, this, passed); } finally { running = outer; }
      };
      id = Reflect.apply(target, self, [run, ...args.slice(1)]) as number;
      if (!repeats) due.set(id, clock() + delay);
      return id;
    });
    // the two clear one list of ids, so either ends either
    for (const clear of ["clearTimeout", "clearInterval"] as const) wrap(clear, (target, self, args) => { due.delete(Number(args[0])); return Reflect.apply(target, self, args); });
    // at the capture of the window, and added before the page is: the page hears the key after the timers of the key before are forgotten
    addEventListener("keydown", (event) => {
      if (!event.isTrusted) return;
      due.clear();
      ranAt = -Infinity;
    }, true);
    const ask = (deadline: number) => ({ pending: [...due.values()].some((at) => at <= deadline), ranAt });
    Object.defineProperty(window, Symbol.for(name), { value: { ask, unnoted } });
  }, NOTES);
}
