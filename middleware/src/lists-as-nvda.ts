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
/** How long the runtime's next word is waited for. While it has no question out it says every few seconds that it is at work (asked.py `say_at_work`), so this is the last guard against a runtime that has died. */
export const ANSWER_MS = 240_000;

interface Ask { id: string; n: number; uid: number; fresh?: boolean; done?: boolean }
interface AtWork { id: string; atWork: number }
type Heard = Window & { __ae?: (message: string) => void; __aeAsked?: Ask; __aeAtWork?: AtWork; __aeCalls?: Set<string>; __aeAskHear?: (message: Ask | AtWork) => void; __aeScrollTarget?: { n: number; element: Node }; __aeScrolled?: Map<Element, { left: number; top: number }> };

/**
 * Reads the lists of headings, landmarks, links, form fields and the rest from the page as it is now, scrolled as NVDA's quick-navigation keys scroll it, and adds them to the test's report (a sweep with the trigger `asked`).
 * Call it where the page is ready to be read, and await it: the page moves until it returns, and is put back where it stood. It does nothing unless the option `scrollAsNvda` is on, and never fails the test.
 * NVDA puts nothing back: with `leaveScrolled` what scrolls inside the page (a carousel, a frame) stays where the reading left it, so that a test that goes on by keyboard meets the page NVDA's user does. The window itself is put back.
 */
export async function readListsAsNvda(page: Page, { leaveScrolled = false }: { leaveScrolled?: boolean } = {}): Promise<void> {
  if (!readRun()?.scrollAsNvda) return;
  try {
    if (!(await page.evaluate(() => typeof (window as Heard).__ae === "function"))) return;      // a browser Foresay did not reach, or none it reads
    await inEachFrame(page, (frame) => frame.evaluate(() => { const w = window as Heard; delete w.__aeScrolled; delete w.__aeAsked; delete w.__aeAtWork; }));
    try { await walk(page); }
    finally { await (leaveScrolled ? putWindowBack(page) : putBack(page)); }
  } catch (error) {
    console.warn(`foresay: the lists were not read as NVDA reads them: ${(error as Error).message.split("\n")[0]}`);
  }
}

/** Scrolls as the runtime asks until it says `done`. A call that leaves before that says so, so that the runtime ends the walk and records why. */
async function walk(page: Page): Promise<void> {
  const id = randomUUID();
  let done = false;
  try {
    await say(page, { e: "asked-lists", id });
    let after = 0;
    let atWork = 0;
    for (;;) {
      const word = await within(ANSWER_MS, page.evaluate(nextWord, { id, after, atWork }));
      if (!word) return;
      if ("atWork" in word) { atWork = word.atWork; continue; }
      if (word.done) { done = true; return; }
      after = word.n;
      if (word.fresh) await putBack(page);
      const { moved, still } = await scrollTo(page, word.n);
      await say(page, { e: "asked-scrolled", id, n: word.n, uid: word.uid, moved, still, fresh: word.fresh });
    }
  } finally {
    if (!done) await say(page, { e: "asked-left", id }).catch(() => {});      // a page that has gone cannot be spoken from, and the runtime hears of its closing
  }
}

/** What `work` gives, or null after `ms`. The time is the test's process's: a test that holds the page's clock (`page.clock`) holds the page's timers. */
async function within<T>(ms: number, work: Promise<T>): Promise<T | null> {
  let timer: ReturnType<typeof setTimeout> | undefined;
  try { return await Promise.race([work, new Promise<null>((resolve) => { timer = setTimeout(() => resolve(null), ms); })]); }
  finally { clearTimeout(timer); }
}

const pause = (ms: number) => new Promise<void>((resolve) => { setTimeout(resolve, ms); });

/** The runtime's next word to this call: a question, `done`, or that it is still at work. Runs in the page. */
function nextWord({ id, after, atWork }: { id: string; after: number; atWork: number }): Promise<Ask | AtWork> {
  const w = window as Heard;
  return new Promise((resolve) => {
    const isNext = (message?: Ask | AtWork) => !!message && message.id === id && ("atWork" in message ? message.atWork > atWork : !!message.done || message.n > after);
    const heard = [w.__aeAsked, w.__aeAtWork].find(isNext);
    if (heard) return resolve(heard);
    w.__aeAskHear = (message) => {
      if (!isNext(message)) return;
      w.__aeAskHear = undefined;
      resolve(message);
    };
  });
}

async function say(page: Page, message: Record<string, unknown>): Promise<void> {
  await page.evaluate((said) => {
    const w = window as Heard;
    const calls = (w.__aeCalls ??= new Set());
    if (said.e === "asked-lists") calls.add(said.id as string);
    // a call whose document has gone does not say that it left: the runtime sees the new document, and records that the page navigated
    if (said.e !== "asked-left" || calls.has(said.id as string)) w.__ae!(JSON.stringify({ t: Date.now(), url: location.href, ...said }));
  }, message);
}

/** Scrolls to the element the runtime handed over for ask `n`, and waits until the page is still. `moved` is false where the element is gone, as NVDA's scroll of it then fails; `still` is false where the page had not stopped at the limit. */
async function scrollTo(page: Page, n: number): Promise<{ moved: boolean; still?: boolean }> {
  for (const frame of page.frames()) {
    const handle = await frame.evaluateHandle((of) => { const target = (window as Heard).__aeScrollTarget; return target?.n === of && target.element.isConnected ? target.element : null; }, n).catch(() => null);
    const element = handle?.asElement() as ElementHandle<Node> | null | undefined;
    if (!element) continue;
    try {
      if (!(await scrollToAsNvda(element))) return { moved: false };
      const stopped = await within(SCROLL_MAX_MS, inEachFrame(page, (of) => of.evaluate(untilStill, SCROLL_STABLE_MS)));
      return { moved: true, still: stopped !== null };
    } catch {
      return { moved: false };      // the element went as it was scrolled to
    }
  }
  return { moved: false };
}

/** Resolves once nothing has scrolled or changed for `stable` ms. Runs in the page. */
function untilStill(stable: number): Promise<void> {
  return new Promise((resolve) => {
    let quiet: ReturnType<typeof setTimeout> | undefined;
    const changed = () => {
      clearTimeout(quiet);
      quiet = setTimeout(done, stable);
    };
    const observer = new MutationObserver(changed);
    function done() {
      clearTimeout(quiet);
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
  await inEachFrame(page, (frame) => putFrameBack(frame));
}

/** Puts the page's own window back, and leaves its boxes and frames as they are. */
async function putWindowBack(page: Page): Promise<void> {
  await putFrameBack(page.mainFrame(), { windowOnly: true }).catch(() => {});
}

async function putFrameBack(frame: Frame, { windowOnly = false } = {}): Promise<void> {
  for (let made = 0; made < BACK_MAX_STEPS && !(await frame.evaluate(stepBack, { step: BACK_STEP, last: false, windowOnly })); made += 1) await pause(BACK_PAUSE_MS);
  await frame.evaluate(stepBack, { step: BACK_STEP, last: true, windowOnly });
}

/** Puts the boxes back (not with `windowOnly`), and the window one step nearer where it stood, or all the way where `last` or it is within a step. Gives whether all is back. Runs in the page. */
function stepBack({ step, last, windowOnly }: { step: number; last: boolean; windowOnly: boolean }): boolean {
  const w = window as Heard;
  const root = document.scrollingElement ?? document.documentElement;
  const scrolled = [...(w.__aeScrolled ?? [])];
  for (const [box, at] of scrolled) if (box !== root && !windowOnly) box.scrollTo({ ...at, behavior: "instant" });
  const to = scrolled.find(([box]) => box === root)?.[1];
  const size = Math.max(1, Math.floor(innerHeight * step));
  if (to && !last && Math.abs(root.scrollTop - to.top) > size) {
    root.scrollTo({ left: to.left, top: root.scrollTop + Math.sign(to.top - root.scrollTop) * size, behavior: "instant" });
    return false;
  }
  if (to) root.scrollTo({ ...to, behavior: "instant" });
  delete w.__aeScrolled;
  return true;
}

/** `work` in every frame of the page; a frame that has gone is passed over. */
async function inEachFrame(page: Page, work: (frame: Frame) => Promise<unknown>): Promise<void> {
  await Promise.all(page.frames().map((frame) => work(frame).catch(() => {})));
}
