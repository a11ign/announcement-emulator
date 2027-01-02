import { readFileSync } from "node:fs";
import process from "node:process";

import type { Page as BrowserPage } from "@playwright/test";

import { asCaptured } from "./as-captured.ts";
import { watchBrowserEnd } from "./browser-end.ts";
import type { WatchedBrowser } from "./browser-end.types.ts";
import { during, isPageClockHeld, letGo, test } from "./clock/page-clock.ts";
import type { InOneStep, Listed, Page } from "./corpus.types.ts";
import { reachField, typeInto as typeText, walkField as chooseField } from "./field.ts";
import { noteFocusTimers } from "./focus-timers.ts";
import { stopWatching, takeNotes } from "./left.ts";
import { phaseNow, TAB_LIMIT_MB, watchMemory } from "./memory.ts";
import type { MemoryProbe } from "./memory.types.ts";
import { allowanceMs, isPacedRun, Pace } from "./moments.ts";
import { openPage } from "./open.ts";
import { readThrough } from "./read-through.ts";
import { scrollThrough } from "./settle.ts";
import { controlHomeBeforeField, holdKeysFromThePage, startAtDocumentStart } from "./start.ts";
import { TURNING_CAP_MS, waitForTurning, watchTimers } from "./turning.ts";
import * as walkFile from "./walk.ts";
import type { Walk } from "./walk.types.ts";
import { LOAD_AGAIN_CAP_MS, loadAgainAsTheBoxDid, loadAgainForTheReadThrough, loadAgainWhereTheWalkLeft, scrollToWalkStart, SETTLE_MS, walkedAsSwept } from "./walk-start.ts";

const listed = JSON.parse(readFileSync(process.env.CORPUS_PAGES ?? new URL("pages.json", import.meta.url), "utf8")) as Page[] | Listed;
const pages = Array.isArray(listed) ? listed : listed.sample;
/** The size is set before the test body, which stays the walk the structure and large projects take unchanged. */
const viewports = new Map<string, NonNullable<Page["viewport"]>>(pages.flatMap((p) => (p.viewport ? [[`keyboard walk of ${p.address}`, p.viewport] as const] : [])));
test.beforeEach(async ({ page }, info) => {
  const viewport = viewports.get(info.title);
  if (viewport) await page.setViewportSize(viewport);
});

/** The walk waits for the page to have the box's age at each step (moments.ts, A11-1230), and the ages it made them at are attached, also where the test threw. */
const momentsOf = new Map(pages.map((p) => [p.address, p.moments]));
/** production_exam.sh reads its old-walk side with an earlier walk.ts, which waits for nothing before a press: it has no `MAX_STOPS` either, and that side keeps no ages. */
const maxStops = "MAX_STOPS" in walkFile ? walkFile.MAX_STOPS : undefined;
const walking = { pace: new Pace(), hasMovedStrips: false };
test.beforeEach(({}, info) => {
  walking.hasMovedStrips = false;
  walking.pace = new Pace(maxStops === undefined ? undefined : momentsOf.get(info.title.replace("keyboard walk of ", "")));
  const { moments } = walking.pace;
  if (!isPacedRun || !moments || !maxStops) return;
  if (info.timeout) test.setTimeout(info.timeout + allowanceMs(moments, maxStops));
});
test.afterEach(async ({}, info) => {
  const { ages } = walking.pace;
  if (ages.length > 0) await info.attach("test-moments.json", { body: JSON.stringify(ages), contentType: "application/json" });
});

/** What each page holds in memory is attached to its test, and a tab over the limit fails that test alone (memory.ts, A11-940). CORPUS_TAB_LIMIT_MB is for the check of it on a local page. */
const TITLE = "keyboard walk of ";
let memory: MemoryProbe | undefined;
test.beforeEach(async ({ browser, context }, info) => {
  const limitMb = Number(process.env.CORPUS_TAB_LIMIT_MB) || TAB_LIMIT_MB;
  memory = undefined;      // a watch that refuses its page leaves none of the test before to be finished
  memory = await watchMemory({ browser, context, info, address: info.title.slice(TITLE.length), limitMb });
});
test.afterEach(() => memory?.finish());
test.afterEach(({ context }) => letGo(context));

// Whether the page went away before the walk's last Tab (left.ts, A11-1153), attached also where the walk threw: agreement/own_page.py reads the page again. An empty list says that it was watched and stayed.
test.beforeEach(() => { takeNotes(); });
test.afterEach(({}, info) => info.attach("test-left.json", { body: JSON.stringify(takeNotes()), contentType: "application/json" }));

/** Whether the browser crashed under the test (browser-end.ts, A11-1191), attached also where the test threw: agreement/own_page.py reads the page again. An empty list says that it was watched and did not. */
const browserEnd: WatchedBrowser = {};
test.beforeEach(({ browser, context }, info) => { browserEnd.watch = watchBrowserEnd(browser, context, () => phaseNow(info)); });
test.afterEach(async ({}, info) => {
  const ends = browserEnd.watch?.take();
  delete browserEnd.watch;
  if (ends) await info.attach("test-browser-end.json", { body: JSON.stringify(ends), contentType: "application/json" });
});

// What scrolls sideways is read through before the load goes quiet (read-through.ts), and a page that turns is waited for until it rests (turning.ts; both A11-935). Above the constants, as the viewport is: from there on
// the structure and large projects take the walk, and they read no strip through and wait for no timer. The time the wait may take is added to the test's own.
test.beforeEach(({ context }) => watchTimers(context));
// The timers a focus sets are noted for its reading to wait for (focus-timers.ts, A11-1128).
test.beforeEach(({ context }) => noteFocusTimers(context));
test.beforeEach(({ context }) => holdKeysFromThePage(context));
/** what passes between the read-through and the lists, for the load to go quiet */
const LOAD_SETTLE_MS = 2500;
const readSideways = async (page: BrowserPage) => {
  walking.hasMovedStrips = (await readThrough(page)) > 0;
  const { timeout } = test.info();      // 0: none, and none is set
  if (timeout) test.setTimeout(timeout + TURNING_CAP_MS);
  await waitForTurning(page, { capMs: walking.pace.turningCapMs(TURNING_CAP_MS, LOAD_SETTLE_MS) });
};
/** Where the box's sweeps left the page is where its walk started, after the lists are swept (walk-start.ts, A11-971). Above the constants too: the structure and large projects walk from the top. */
const walkStarts = new Map(pages.map((p) => [p.address, p.walkStart]));
const startWhereBoxDid = (page: BrowserPage, address: string) => scrollToWalkStart(page, process.platform === "linux" ? walkStarts.get(address) : undefined);      // a macOS reading stays as it was
// A page the box loaded again is loaded again, after the lists are swept, which the box read from the first load (walk-start.ts, A11-991, A11-1188). Above the constants too: the structure and large projects load theirs once.
// Where the box sweeps, a reading with `scrollAsNvda` on also reads the lists from the live page (`readListsAsNvda`, which does nothing with the option off; A11-1127): before the page is loaded again, on the page the box swept.
const LISTS_CAP_MS = 1_800_000;      // two walks under a step plan, each within the runtime's own limit of 900 s
/**
 * The page that holds `address` for the reading of the live page: `page` itself, or, where a paced walk moved a strip of it ahead of the lists (read-through.ts), one loaded again that has the age at which the box
 * began its read-through. The reading's own read-through then moves the strips, from where they stand after a load (A11-1267).
 */
const loadForTheReadThrough = async (page: BrowserPage, address: string) => {
  if (!isPacedRun || !walking.hasMovedStrips) return page;
  const loaded = await loadAgainForTheReadThrough(page, address);
  await walking.pace.reach(loaded, "reads");
  return loaded;
};
/** The second load of the page at `address`, where the box loaded it again before its walk, with the wait after it that the walk's pace leaves. */
const secondLoadOf = (address: string) => {
  const walkStart = process.platform === "linux" ? walkStarts.get(address) : undefined;
  return walkStart && { ...walkStart, settleMs: walking.pace.settleMs({ press: 0 }, SETTLE_MS) };
};
const loadAgain = async (page: BrowserPage, address: string) => {
  await walking.pace.reach(page, "lists");
  let read = page;
  if (process.env.ANNOUNCEMENT_EMULATOR_SCROLL_AS_NVDA === "1") {
    const { timeout } = test.info();      // 0: none, and none is set
    if (timeout) test.setTimeout(timeout + LISTS_CAP_MS);
    const { readListsAsNvda } = await import("@a11ign/foresay-playwright");      // only where it is used: a copy of the suite under another config need not resolve the package
    const isLeaveScrolled = walkedAsSwept(walkStarts.get(address));
    read = await loadForTheReadThrough(page, address);
    await during(read, readListsAsNvda(read, { leaveScrolled: isLeaveScrolled }));      // the box's sweeps put no strip back before its walk (A11-1149)
  }
  return loadAgainAsTheBoxDid(read, address, secondLoadOf(address));
};

/** The watch of the page (left.ts) ends at the walk's last Tab. Here and not in walk.ts, which production_exam.sh takes from an earlier commit for its old-walk side; above the constants, as the rest of this is. */
const tabThrough = async (page: BrowserPage) => {
  const walk = await walkFile.tabThrough(page, { beforeTab: (press) => walking.pace.reach(page, { press }), afterTab: (press) => walking.pace.landed(page, press) });
  stopWatching();
  return walk;
};
/**
 * Where the walk left the page (`hasLeft`), loads `address` again in `page` before the probes, as the box does (A11-1187), and gives the page that holds it. A Linux reading's, as the other second load is.
 * A paced walk loads it again also where the box did though its walk stayed (moments.ts).
 * Above the constants too: the structure and large projects keep their walk.
 */
const loadAgainIfLeft = async (page: BrowserPage, address: string, { hasLeft }: Pick<Walk, "hasLeft">) => {
  const probed = await loadAgainWhereLeft(page, address, { hasLeft });
  await walking.pace.reach(probed, "escape");
  return probed;
};
const loadAgainWhereLeft = async (page: BrowserPage, address: string, { hasLeft }: Pick<Walk, "hasLeft">) => {
  const { pace } = walking;
  if (!(hasLeft || pace.reloadsBeforeEscape) || process.platform !== "linux") return page;
  const { timeout } = test.info();
  if (timeout) test.setTimeout(timeout + LOAD_AGAIN_CAP_MS);
  return loadAgainWhereTheWalkLeft(page, address, { settleMs: pace.settleMs("escape", SETTLE_MS), ...(!hasLeft && { why: "the box loaded the page again" }) });
};

/**
 * Where the walk holds the page's clock, the whole `walk` is one step: Playwright looks for the step of a call that is in none through every call before it, which took most of a long page's reading.
 * Above the constants too: the structure and large projects make no step.
 */
const inOneStep: InOneStep = (walk) => (isPageClockHeld ? test.step("the walk", walk) : walk());
/** The walk's field in `page`, from where the box's edit-field key starts: its `Control+Home` puts the caret and the scroll at the document's start, wherever the last Tab left them (`_set_selection`, browseMode.py:1973; A11-1284, 18114). */
const walkField = async (page: BrowserPage) => {
  await controlHomeBeforeField(page);
  return chooseField(page);
};
/** Types `typed` into `field`. Where the walk holds the page's clock, the page is then given a second of its own: nothing goes on in it unless the walk waits. */
const typeInto = async (field: Parameters<typeof typeText>[0], typed: string) => {
  await walking.pace.reach(field.page(), "typing");
  await typeText(field, typed);
  if (isPageClockHeld) await field.page().waitForTimeout(1000);
};

/**
 * A keyboard walk of a real page, as a team's end-to-end test might do it: open it, Tab through it as far as the fleet's walk may (./walk.ts), press Escape, and type into the first text field.
 * The steps are the ones the fleet's focus probes take (screenreader-worker `probeFocusOrder`, `probeDialogEscape`, `probeTypedFeedback`, read at 5cfcc5a; the table is in
 * results/agreement/rule.md), written as plain Playwright. Nothing here knows about a screen reader.
 */
const TYPED = "123456";

for (const { address } of pages) {
  test(`keyboard walk of ${address}`, ({ page: first }) => inOneStep(async () => {
    const { page: opened, opens } = await openPage(first, address);      // a second page where the browser crashed on the load (A11-868)
    await test.info().attach("test-opens.json", { body: JSON.stringify({ opens }), contentType: "application/json" });
    await asCaptured(opened);      // calmed, and one Escape sent, as the fleet has done before it reads (as-captured.ts, A11-865)
    await scrollThrough(opened);      // the page drawn all the way down before the load goes quiet (settle.ts, A11-761)
    await readSideways(opened);
    await opened.waitForTimeout(LOAD_SETTLE_MS);
    const page = await loadAgain(opened, address);      // where the box did (walk-start.ts, A11-991)
    await startWhereBoxDid(page, address);      // scrolled to where the box's walk was (walk-start.ts, A11-971)
    await startAtDocumentStart(page);

    const { stops, ended, hasLeft } = await tabThrough(page);
    // What the test itself did, so that a report that is shorter than the walk can be read against it (A11-623): the stops it saw, and what ended the walk.
    // A walk in which no Tab moved the focus goes on: the fleet's probes still press Escape and type (A11-902). It is said here, so that it is not silent.
    const hasNoStop = !stops.some(Boolean);
    await test.info().attach("test-walk.json", { body: JSON.stringify({ stops, ended, noStop: hasNoStop }), contentType: "application/json" });
    if (hasNoStop) console.warn(`keyboard walk of ${address}: no Tab moved the focus off the body, and the walk goes on to Escape and typing`);

    const probed = await loadAgainIfLeft(page, address, { hasLeft });
    await probed.keyboard.press("Escape");
    await probed.keyboard.press("Escape");

    const field = await walkField(probed);
    const reach = await reachField(field);
    await test.info().attach("test-field.json", { body: JSON.stringify(reach), contentType: "application/json" });
    if (reach.reached !== "none") await typeInto(field, TYPED);
  }));
}
