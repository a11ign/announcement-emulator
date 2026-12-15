import type { Page } from "@playwright/test";

// A keyboard walk of a page, as a team's end-to-end test might do it: Tab through it until focus comes round again. The steps are the ones the fleet's focus probe takes (screenreader-worker `probeFocusOrder`, read at 5cfcc5a),
// written as plain Playwright. Nothing here knows about a screen reader.
const MAX_STOPS = 150;
const CYCLE = 3;
// How long the walk waits after each Tab. The fleet presses Tab through NVDA and waits for it to say the control before it presses the next, a second or more apart. A test that presses at the speed of the protocol is
// faster than any user, and a page can take a Tab pressed that soon after the one before and do nothing with it: nsw.gov.au's carousel kept the focus on one slide for 17 and for 37 presses in a row, which used up the
// cap on one link and left every control after them untouched (A11-623). With this wait it moves on at each press but a few.
export const TAB_PACE_MS = 100;

export type Walk = { stops: string[]; ended: "cycled" | "cap" };

const cycled = (stops: string[]): boolean => stops.length >= CYCLE * 2 && stops.slice(-CYCLE).every((stop, i) => stop === stops[i]);

/** The stops the walk met, as `tag#id:text` of the element that had the focus after each Tab (`""` where none did), and what ended it. */
export async function tabThrough(page: Page): Promise<Walk> {
  const stops: string[] = [];
  for (let i = 0; i < MAX_STOPS && !cycled(stops); i += 1) {
    await page.keyboard.press("Tab");
    await page.waitForTimeout(TAB_PACE_MS);
    stops.push(await page.evaluate(() => { const el = document.activeElement; return el && el !== document.body ? `${el.tagName}#${el.id}:${(el.textContent ?? "").trim().slice(0, 30)}` : ""; }));
  }
  return { stops, ended: cycled(stops) ? "cycled" : "cap" };
}
