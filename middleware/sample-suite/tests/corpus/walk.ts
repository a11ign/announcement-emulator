import type { Page } from "@playwright/test";
import { tabWalk } from "./memory.ts";
import { agreementRun, readingEnded } from "./reading.ts";

// A keyboard walk of a page: Tab through it as far as the fleet's focus probe can (screenreader-worker `probeFocusOrder`, read at 5cfcc5a), written as plain Playwright. Nothing here knows about a screen reader.
// The probe stops at its cap of 150 (`FLEET_CAP`), or where the last three things NVDA SAID are the first three again. A test cannot know what would be said, and the probe often goes round a page more than once: a control reads
// differently the second time (marksandspencer.com), or a dialog's ring begins one stop late (trello.com). So the walk goes on to the cap, and says whether the focus came round on the way (A11-627). measure.py cuts the
// fleet's walk and this one to their first laps (A11-965): stops past the first lap are not counted against the figure, and none of the figure's stops is matched by them.
const FLEET_CAP = 150;
// The fleet's 150 stops begin where its walk begins, which on some pages is one stop after this walk's first (A11-761: 18148, 18173). Its last stop is then this walk's 151st, which a walk of 150 never made, so that stop had no counterpart
// (stop 149, on 11 development pages in both builds). Stops past what the fleet walked are in no figure (measure.py), so the margin costs nothing where the starts agree.
export const START_MARGIN = 10;
export const MAX_STOPS = FLEET_CAP + START_MARGIN;
const CYCLE = 3;
// How long the walk waits after each Tab. The fleet presses Tab through NVDA and waits for it to say the control before it presses the next, a second or more apart. A test that presses at the speed of the protocol is
// faster than any user, and a page can take a Tab pressed that soon after the one before and do nothing with it: nsw.gov.au's carousel kept the focus on one slide for 17 and for 37 presses in a row, which used up the
// cap on one link and left every control after them untouched (A11-623).
// A menu that opens on focus opens after a delay: 200 ms on the saved page 18112 (189 to 202 ms in 16 measurements), where a walk at 100 ms had left the link before its submenu was there, and missed the 108 links the fleet
// walked (A11-875). The fleet's presses are 686 ms apart at the least and 803 ms at the median. A menu with a delay over this wait is still missed.
export const TAB_PACE_MS = 300;

// `left`: a Tab within the fleet's cap took the keyboard out of the page, which the document says of itself. The box then loads the page again before its key probes (walk-start.ts, A11-1187).
export type Walk = { stops: string[]; ended: "cycled" | "cap"; left: boolean };

// In an agreement run the next Tab also waits for the reading of this stop (./reading.ts): a key pressed while a slider still moves is a key the fleet never pressed (18663's slider ignores it, A11-1058).

const cycled = (stops: string[]): boolean => stops.length >= CYCLE * 2 && stops.slice(-CYCLE).every((stop, i) => stop === stops[i]);

/** The stops the walk met, as `tag#id:text` of the element that had the focus after each Tab (`""` where none did), and whether the first three stops came again on the way (`"cycled"`) or had not by the cap (`"cap"`). */
export async function tabThrough(page: Page, { waitForReading = agreementRun, tabs = MAX_STOPS } = {}): Promise<Walk> {
  const stops: string[] = [];
  let cameRound = false;
  let left = false;
  tabWalk.state = "under way";
  for (let i = 0; i < tabs; i += 1) {
    await page.keyboard.press("Tab");
    await page.waitForTimeout(TAB_PACE_MS);
    if (waitForReading) await readingEnded(page);
    const { stop, held } = await page.evaluate(() => { const el = document.activeElement; return { stop: el && el !== document.body ? `${el.tagName}#${el.id}:${(el.textContent ?? "").trim().slice(0, 30)}` : "", held: document.hasFocus() }; });
    stops.push(stop);
    left ||= !held && i < FLEET_CAP;
    cameRound ||= cycled(stops);
  }
  tabWalk.state = "done";
  return { stops, ended: cameRound ? "cycled" : "cap", left };
}
