import type { Page } from "@playwright/test";

// A keyboard walk of a page: Tab through it as far as the fleet's focus probe can (screenreader-worker `probeFocusOrder`, read at 5cfcc5a), written as plain Playwright. Nothing here knows about a screen reader.
// The probe stops at its cap of 150 (`FLEET_CAP`), or where the last three things NVDA SAID are the first three again. A test cannot know what would be said, and the probe often goes round a page more than once: a control reads
// differently the second time (marksandspencer.com), or a dialog's ring begins one stop late (trello.com). So the walk goes on to the cap, and says whether the focus came round on the way (A11-627). measure.py cuts the
// fleet's walk to its first lap and reads this one whole: stops past what the fleet walked are not counted against the figure, but the figure's stops can be matched by them (results/dev-loop/README.md, pass 15).
const FLEET_CAP = 150;
// The fleet's 150 stops begin where its walk begins, and on 11 of the development set's 60 pages that is one stop after this walk's first (the first link, 18148's `timeanddate dot com`, is not the fleet's first stop): the fleet's last stop is then this walk's 151st, and this one,
// that ended at 150, had nothing to match it with (A11-761: `no counterpart, stops` at stop 149 on 11 pages, in both builds). Stops past what the fleet walked are in no figure (measure.py), so the margin costs nothing where the starts agree.
export const START_MARGIN = 10;
export const MAX_STOPS = FLEET_CAP + START_MARGIN;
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
