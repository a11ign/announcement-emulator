import type { Page } from "@playwright/test";

// A keyboard walk of a page: Tab through it as far as the fleet's focus probe can (screenreader-worker `probeFocusOrder`, read at 5cfcc5a), written as plain Playwright. Nothing here knows about a screen reader.
// The probe stops at its cap of 150, or where the last three things NVDA SAID are the first three again. A test cannot know what would be said, and the probe often goes round a page more than once: a control reads
// differently the second time (marksandspencer.com), or a dialog's ring begins one stop late (trello.com). So the walk goes on to the cap, and says whether the focus came round on the way (A11-627). measure.py cuts the
// fleet's walk to its first lap and reads this one whole: stops past what the fleet walked are not counted against the figure, but the figure's stops can be matched by them (results/dev-loop/README.md, pass 15).
const MAX_STOPS = 150;
const CYCLE = 3;
// How long the walk waits after each Tab. The fleet presses Tab through NVDA and waits for it to say the control before it presses the next, a second or more apart. A test that presses at the speed of the protocol is
// faster than any user, and a page can take a Tab pressed that soon after the one before and do nothing with it: nsw.gov.au's carousel kept the focus on one slide for 17 and for 37 presses in a row, which used up the
// cap on one link and left every control after them untouched (A11-623). With this wait it moves on at each press but a few.
export const TAB_PACE_MS = 100;

export type Walk = { stops: string[]; ended: "cycled" | "cap" };

const cycled = (stops: string[]): boolean => stops.length >= CYCLE * 2 && stops.slice(-CYCLE).every((stop, i) => stop === stops[i]);

/** The stops the walk met, as `tag#id:text` of the element that had the focus after each Tab (`""` where none did), and whether the first three stops came again on the way (`"cycled"`) or had not by the cap (`"cap"`). */
export async function tabThrough(page: Page): Promise<Walk> {
  const stops: string[] = [];
  let cameRound = false;
  for (let i = 0; i < MAX_STOPS; i += 1) {
    await page.keyboard.press("Tab");
    await page.waitForTimeout(TAB_PACE_MS);
    stops.push(await page.evaluate(() => { const el = document.activeElement; return el && el !== document.body ? `${el.tagName}#${el.id}:${(el.textContent ?? "").trim().slice(0, 30)}` : ""; }));
    cameRound ||= cycled(stops);
  }
  return { stops, ended: cameRound ? "cycled" : "cap" };
}

/**
 * Puts the walk's first Tab at the start of the document, as the fleet's walk does (screenreader-worker `resetFocusToDocumentStart`; A11-718, a deliberate change of the measure, Owner 2026-12-19).
 * The fleet only blurs, and NVDA's `Control+Home` caret supplies the start. A test has no caret, and in Chromium a blur empties `document.activeElement` but leaves the sequential focus navigation starting point
 * where the focus was (A11-638), so a page whose editor takes the focus on load (jsfiddle.net) is walked from inside the editor. So the test moves the starting point itself: it focuses a `tabindex="-1"` element placed
 * first in the body, which makes that the starting point, and removes it, so that the walk and the tree read the page's own DOM. The element is out of the layout and out of the tab order, and the scroll is left alone.
 */
export async function startAtDocumentStart(page: Page): Promise<void> {
  await page.evaluate(() => {
    (document.activeElement as HTMLElement | null)?.blur();
    const start = document.createElement("span");
    start.tabIndex = -1;
    start.style.cssText = "position:absolute;width:0;height:0;overflow:hidden";
    document.body.prepend(start);
    start.focus({ preventScroll: true });
    start.remove();
  });
}
