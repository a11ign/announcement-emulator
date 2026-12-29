import { randomUUID } from "node:crypto";
import type { ElementHandle, Frame, Page } from "@playwright/test";
import { readRun } from "./run.ts";
import { scrollToAsNvda } from "./scroll-as-nvda.ts";

// The test's side of the option `scrollAsNvda` (A11-1127): the runtime walks the page as NVDA's quick-navigation keys do and says where NVDA scrolls, and this scrolls there, in the test's process
// (middleware/runtime/predictor/asked.py, asked_page.py).

/** The fleet's rule for a page that has stopped after a scroll: this long with no scroll and no change, and at most this long. */
export const SCROLL_STABLE_MS = 100;
export const SCROLL_MAX_MS = 1000;
// the steps the window is put back in, as the sample suite's `settle.ts` scrolls: a page may judge a scroll from each event of it
export const BACK_STEP = 0.9;
export const BACK_PAUSE_MS = 250;
const BACK_MAX_STEPS = 40;
/** How long the runtime's next word is waited for, the load sweep that may be ahead of the walk included. */
const ANSWER_MS = 240_000;

interface Ask { id: string; n: number; uid: number; fresh?: boolean; done?: boolean }
type Heard = Window & { __ae?: (message: string) => void; __aeAsked?: Ask; __aeHear?: (message: Ask) => void; __aeScrollTarget?: { n: number; element: Node }; __aeScrolled?: Map<Element, { left: number; top: number }> };

/**
 * Reads the lists of headings, landmarks, links, form fields and the rest from the page as it is now, scrolled as NVDA's quick-navigation keys scroll it, and adds them to the test's report (a sweep with the trigger `asked`).
 * Call it where the page is ready to be read, and await it: the page moves until it returns, and is put back where it stood. It does nothing unless the option `scrollAsNvda` is on, and never fails the test.
 */
export async function readListsAsNvda(page: Page): Promise<void> {
  if (!readRun()?.scrollAsNvda) return;
  try {
    if (!(await page.evaluate(() => typeof (window as Heard).__ae === "function"))) return;      // a browser Foresay did not reach, or none it reads
    await inEachFrame(page, (frame) => frame.evaluate(() => { const w = window as Heard; delete w.__aeScrolled; delete w.__aeAsked; }));
    try { await walk(page); }
    finally { await putBack(page); }
  } catch (error) {
    console.warn(`foresay: the lists were not read as NVDA reads them: ${(error as Error).message.split("\n")[0]}`);
  }
}

async function walk(page: Page): Promise<void> {
  const id = randomUUID();
  await say(page, { e: "asked-lists", id });
  let after = 0;
  for (;;) {
    const ask = await page.evaluate(nextAsk, { id, after, ms: ANSWER_MS });
    if (!ask || ask.done) return;
    after = ask.n;
    if (ask.fresh) await putBack(page);
    const moved = await scrollTo(page, ask.n);
    await say(page, { e: "asked-scrolled", id, n: ask.n, uid: ask.uid, moved, fresh: ask.fresh });
  }
}

/** The runtime's next word to this call, or null where none came. Runs in the page. */
function nextAsk({ id, after, ms }: { id: string; after: number; ms: number }): Promise<Ask | null> {
  const w = window as Heard;
  return new Promise((resolve) => {
    const isNext = (message?: Ask) => !!message && message.id === id && (!!message.done || message.n > after);
    if (isNext(w.__aeAsked)) return resolve(w.__aeAsked!);
    const timer = setTimeout(() => resolve(null), ms);
    w.__aeHear = (message) => {
      if (!isNext(message)) return;
      clearTimeout(timer);
      w.__aeHear = undefined;
      resolve(message);
    };
  });
}

async function say(page: Page, message: Record<string, unknown>): Promise<void> {
  await page.evaluate((said) => (window as Heard).__ae!(JSON.stringify({ t: Date.now(), url: location.href, ...said })), message);
}

/** Scrolls to the element the runtime handed over for ask `n`, and waits until the page is still. Gives whether anything moved: false where the element is gone, as NVDA's scroll of it then fails. */
async function scrollTo(page: Page, n: number): Promise<boolean> {
  for (const frame of page.frames()) {
    const handle = await frame.evaluateHandle((of) => { const target = (window as Heard).__aeScrollTarget; return target?.n === of && target.element.isConnected ? target.element : null; }, n).catch(() => null);
    const element = handle?.asElement() as ElementHandle<Node> | null | undefined;
    if (!element) continue;
    try {
      if (!(await scrollToAsNvda(element))) return false;
      await inEachFrame(page, (of) => of.evaluate(untilStill, { stable: SCROLL_STABLE_MS, max: SCROLL_MAX_MS }));
      return true;
    } catch {
      return false;      // the element went as it was scrolled to
    }
  }
  return false;
}

/** Resolves once nothing has scrolled or changed for `stable` ms, or after `max`. Runs in the page. */
function untilStill({ stable, max }: { stable: number; max: number }): Promise<void> {
  return new Promise((resolve) => {
    let quiet: ReturnType<typeof setTimeout> | undefined;
    const changed = () => {
      clearTimeout(quiet);
      quiet = setTimeout(done, stable);
    };
    const observer = new MutationObserver(changed);
    const cap = setTimeout(() => done(), max);
    function done() {
      clearTimeout(quiet);
      clearTimeout(cap);
      observer.disconnect();
      removeEventListener("scroll", changed, true);
      resolve();
    }
    observer.observe(document, { subtree: true, childList: true, attributes: true, characterData: true });
    addEventListener("scroll", changed, true);
    changed();
  });
}

/** Puts every box that was scrolled back where it stood, the windows last and in steps. */
async function putBack(page: Page): Promise<void> {
  await inEachFrame(page, (frame) => frame.evaluate(async ({ step, pause, steps }) => {
    const w = window as Heard;
    const root = document.scrollingElement ?? document.documentElement;
    const scrolled = [...(w.__aeScrolled ?? [])];
    delete w.__aeScrolled;
    for (const [box, at] of scrolled) if (box !== root) box.scrollTo({ ...at, behavior: "instant" });
    const to = scrolled.find(([box]) => box === root)?.[1];
    if (!to) return;
    const size = Math.max(1, Math.floor(innerHeight * step));
    for (let made = 0; made < steps && Math.abs(root.scrollTop - to.top) > size; made += 1) {
      root.scrollTo({ left: to.left, top: root.scrollTop + Math.sign(to.top - root.scrollTop) * size, behavior: "instant" });
      await new Promise((resolve) => setTimeout(resolve, pause));
    }
    root.scrollTo({ ...to, behavior: "instant" });
  }, { step: BACK_STEP, pause: BACK_PAUSE_MS, steps: BACK_MAX_STEPS }));
}

/** `work` in every frame of the page; a frame that has gone is passed over. */
async function inEachFrame(page: Page, work: (frame: Frame) => Promise<unknown>): Promise<void> {
  await Promise.all(page.frames().map((frame) => work(frame).catch(() => {})));
}
