import process from "node:process";

import type { Frame, JSHandle, Page } from "@playwright/test";

import { isPageClockHeld, STEP_MS } from "./clock/page-clock.ts";
import type { PageBeingRead } from "./reading.types.ts";

/**
 * The fleet goes on after a key only once the page is still (screenreader-worker `waitForScrollToSettle`, `SCROLL_STABLE_MS` 100, `SCROLL_MAX_MS` 1000), then has NVDA say where it is. A key pressed while the page still
 * moves is one the fleet never pressed. So in an agreement run the walk's next key waits for the middleware's reading (runtime/page_script.py `__aeReading`), which ends once the scroll and the focused element have been
 * still for 100 ms and nothing the focus set off is still to come (a timer, ./focus-timers.ts; an animation or transition), or at 1 s. A page that does not move has had it within the walk's pace, and waits no
 * longer (A11-1058, A11-1128).
 */
export const agreementRun = !!process.env.ANNOUNCEMENT_EMULATOR_REPORT_FOCUS;
const READING_GUARD_MS = 2000;      // past the reading's own 1 s limit: only a frame that cannot answer gets this far

/** Waits until the reading of the focused element has ended, in the frame that holds the focus: each frame on the way down to it is asked, and one with no listener has nothing to wait for. */
export async function readingEnded(page: Page): Promise<void> {
  try {
    for (let frame: Frame | null = page.mainFrame(); frame; ) {
      await frameReadingEnded(page, frame);
      const active: JSHandle<Element | null> = await frame.evaluateHandle(() => { let at = document.activeElement; while (at?.shadowRoot?.activeElement) at = at.shadowRoot.activeElement; return at; });
      frame = (await active.asElement()?.contentFrame()) ?? null;
    }
  } catch { /* a frame that left, or cannot answer: the walk goes on, as it would with no reading */ }
}

/** Waits until `frame` of `page` has no reading under way. Where the walk holds the page's clock the frame is asked between its steps, as nothing goes on in it while it stands. */
async function frameReadingEnded(page: Page, frame: Frame): Promise<void> {
  if (isPageClockHeld) await readingEndedAtThisStep(page, frame);
  else await frame.waitForFunction(() => !(globalThis as PageBeingRead).__aeReading?.(), undefined, { polling: 20, timeout: READING_GUARD_MS });
}

/** The same wait, of `frame`, in steps of the time of `page`. */
async function readingEndedAtThisStep(page: Page, frame: Frame): Promise<void> {
  const isReading = () => frame.evaluate(() => !!(globalThis as PageBeingRead).__aeReading?.());
  for (let left = READING_GUARD_MS; left > 0 && (await isReading()); left -= STEP_MS) await page.waitForTimeout(STEP_MS);
}
