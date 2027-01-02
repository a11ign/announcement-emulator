import process from "node:process";

import type { Frame, JSHandle, Page } from "@playwright/test";

import { isPageClockHeld, STEP_MS } from "./clock/page-clock.ts";
import type { FrameTask, PageBeingRead } from "./reading.types.ts";

/**
 * The fleet goes on after a key only once the page is still (screenreader-worker `waitForScrollToSettle`, `SCROLL_STABLE_MS` 100, `SCROLL_MAX_MS` 1000), then has NVDA say where it is. A key pressed while the page still
 * moves is one the fleet never pressed. So in an agreement run the walk's next key waits for the middleware's reading (runtime/page_script.py `__aeReading`), which ends once the scroll and the focused element have been
 * still for 100 ms and nothing the focus set off is still to come (a timer, ./focus-timers.ts; an animation or transition), or at 1 s. A page that does not move has had it within the walk's pace, and waits no
 * longer (A11-1058, A11-1128). Where the walk is paced and the box's records say when it asked NVDA+Tab, the reading ends then instead (A11-1234).
 */
export const agreementRun = !!process.env.ANNOUNCEMENT_EMULATOR_REPORT_FOCUS;
const READING_GUARD_MS = 2000;      // past the reading's own 1 s limit: only a frame that cannot answer gets this far

/**
 * Waits until the reading of the focused element has ended, in the frame that holds the focus: each frame of `page` on the way down to it is asked, and one with no listener has nothing to wait for. `askInMs`: when the reading
 * is to end, where it was told so (`askReading`).
 */
export async function readingEnded(page: Page, askInMs = 0): Promise<void> {
  const guardMs = Math.max(READING_GUARD_MS, askInMs + READING_GUARD_MS / 2);
  await eachFocusedFrame(page, (frame) => frameReadingEnded(page, frame, guardMs));
}

/** Tells the reading under way of the focused element of `page` that NVDA+Tab is asked of it in `ms` (runtime/page_script.py `__aeAskReading`, A11-1234). */
export async function askReading(page: Page, ms: number): Promise<void> {
  await eachFocusedFrame(page, (frame) => frame.evaluate((askInMs) => { (globalThis as PageBeingRead).__aeAskReading?.(askInMs); }, ms));
}

/** Does `work` in each frame of `page` on the way down to the one that holds the focus. */
async function eachFocusedFrame(page: Page, work: FrameTask): Promise<void> {
  try {
    for (let frame: Frame | null = page.mainFrame(); frame; ) {
      await work(frame);
      const active: JSHandle<Element | null> = await frame.evaluateHandle(() => { let at = document.activeElement; while (at?.shadowRoot?.activeElement) at = at.shadowRoot.activeElement; return at; });
      frame = (await active.asElement()?.contentFrame()) ?? null;
    }
  } catch { /* a frame that left, or cannot answer: the walk goes on, as it would with no reading */ }
}

/** Waits until `frame` of `page` has no reading under way, for `guardMs` at most. Where the walk holds the page's clock the frame is asked between its steps, as nothing goes on in it while it stands. */
async function frameReadingEnded(page: Page, frame: Frame, guardMs: number): Promise<void> {
  if (isPageClockHeld) await readingEndedAtThisStep(page, frame, guardMs);
  else await frame.waitForFunction(() => !(globalThis as PageBeingRead).__aeReading?.(), undefined, { polling: 20, timeout: guardMs });
}

/** The same wait, of `frame`, in steps of the time of `page`, `guardMs` of it at most. */
async function readingEndedAtThisStep(page: Page, frame: Frame, guardMs: number): Promise<void> {
  const isReading = () => frame.evaluate(() => !!(globalThis as PageBeingRead).__aeReading?.());
  for (let left = guardMs; left > 0 && (await isReading()); left -= STEP_MS) await page.waitForTimeout(STEP_MS);
}
