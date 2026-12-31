import { readFileSync } from "node:fs";
import process from "node:process";
import { test, type Page as BrowserPage } from "@playwright/test";
import { tabThrough as pressTabs } from "./walk.ts";
import { asCaptured } from "./as-captured.ts";
import { scrollThrough } from "./settle.ts";
import { readThrough } from "./read-through.ts";
import { TURNING_CAP_MS, waitForTurning, watchTimers } from "./turning.ts";
import { noteFocusTimers } from "./focus-timers.ts";
import { holdKeysFromThePage, startAtDocumentStart } from "./start.ts";
import { openPage } from "./open.ts";
import { loadAgainAsTheBoxDid, scrollToWalkStart, walkedAsSwept, type WalkStart } from "./walk-start.ts";
import { reachField, typeInto, walkField } from "./field.ts";
import { phaseNow, TAB_LIMIT_MB, watchMemory, type MemoryProbe } from "./memory.ts";
import { watchBrowserEnd, type BrowserEndWatch } from "./browser-end.ts";
import { stopWatching, takeNotes } from "./left.ts";

// The pages are the ones of ./pages.json, or of the file CORPUS_PAGES names: a list of `{ address }`, or select_pages.py's output (its `sample`). The steps below do not depend on which.
// A page may carry the `viewport` its fleet records say it was captured in (agreement/capture_viewport.py, A11-644): it is read at that size. One that carries none is read at the project's, which is Foresay's own default, the fleet's.
// Its `walkStart` is where the box's walk started from (walk-start.ts, A11-971): a page that carries none is walked from the top.
type Page = { address: string; viewport?: { width: number; height: number }; walkStart?: WalkStart };
const listed = JSON.parse(readFileSync(process.env.CORPUS_PAGES ?? new URL("./pages.json", import.meta.url), "utf8")) as Page[] | { sample: Page[] };
const pages = Array.isArray(listed) ? listed : listed.sample;
// The size is set before the test body, which stays the walk the structure and large projects take unchanged.
const viewports = new Map<string, NonNullable<Page["viewport"]>>(pages.flatMap((p) => (p.viewport ? [[`keyboard walk of ${p.address}`, p.viewport] as const] : [])));
test.beforeEach(async ({ page }, info) => {
  const viewport = viewports.get(info.title);
  if (viewport) await page.setViewportSize(viewport);
});

// What each page holds in memory is attached to its test, and a tab over the limit fails that test alone (memory.ts, A11-940). CORPUS_TAB_LIMIT_MB is for the check of it on a local page.
const TITLE = "keyboard walk of ";
let memory: MemoryProbe | undefined;
test.beforeEach(async ({ browser, context }, info) => {
  const limitMb = Number(process.env.CORPUS_TAB_LIMIT_MB) || TAB_LIMIT_MB;
  memory = undefined;      // a watch that refuses its page leaves none of the test before to be finished
  memory = await watchMemory({ browser, context, info, address: info.title.slice(TITLE.length), limitMb });
});
test.afterEach(() => memory?.finish());

// Whether the page went away before the walk's last Tab (left.ts, A11-1153), attached also where the walk threw: agreement/own_page.py reads the page again. An empty list says that it was watched and stayed.
test.beforeEach(() => { takeNotes(); });
// eslint-disable-next-line no-empty-pattern -- Playwright reads the first parameter as the fixtures asked for: none
test.afterEach(({}, info) => info.attach("test-left.json", { body: JSON.stringify(takeNotes()), contentType: "application/json" }));

// Whether the browser crashed under the test (browser-end.ts, A11-1191), attached also where the test threw: agreement/own_page.py reads the page again. An empty list says that it was watched and did not.
let browserEnd: BrowserEndWatch | undefined;
test.beforeEach(({ browser, context }, info) => { browserEnd = watchBrowserEnd(browser, context, () => phaseNow(info)); });
// eslint-disable-next-line no-empty-pattern -- Playwright reads the first parameter as the fixtures asked for: none
test.afterEach(async ({}, info) => {
  const ends = browserEnd?.take();
  browserEnd = undefined;      // a test whose watch did not start takes none of the test before
  if (ends) await info.attach("test-browser-end.json", { body: JSON.stringify(ends), contentType: "application/json" });
});

// What scrolls sideways is read through before the load goes quiet (read-through.ts), and a page that turns is waited for until it rests (turning.ts; both A11-935). Above the constants, as the viewport is: from there on
// the structure and large projects take the walk, and they read no strip through and wait for no timer. The time the wait may take is added to the test's own.
test.beforeEach(({ context }) => watchTimers(context));
// The timers a focus sets are noted for its reading to wait for (focus-timers.ts, A11-1128).
test.beforeEach(({ context }) => noteFocusTimers(context));
test.beforeEach(({ context }) => holdKeysFromThePage(context));
const readSideways = async (page: BrowserPage) => {
  await readThrough(page);
  const { timeout } = test.info();      // 0: none, and none is set
  if (timeout) test.setTimeout(timeout + TURNING_CAP_MS);
  await waitForTurning(page);
};
// Where the box's sweeps left the page is where its walk started, after the lists are swept (walk-start.ts, A11-971). Above the constants too: the structure and large projects walk from the top.
const walkStarts = new Map(pages.map((p) => [p.address, p.walkStart]));
const startWhereBoxDid = (page: BrowserPage, address: string) => scrollToWalkStart(page, process.platform === "linux" ? walkStarts.get(address) : undefined);      // a macOS reading stays as it was
// A feed the box loaded again is loaded again, after the lists are swept, which the box read from the first load (walk-start.ts, A11-991). Above the constants too: the structure and large projects load theirs once.
// Where the box sweeps, a reading with `scrollAsNvda` on also reads the lists from the live page (`readListsAsNvda`, which does nothing with the option off; A11-1127): before the feed is loaded again, on the page the box swept.
const LISTS_CAP_MS = 1_800_000;      // two walks under a step plan, each within the runtime's own limit of 900 s
const loadAgain = async (page: BrowserPage, address: string) => {
  if (process.env.ANNOUNCEMENT_EMULATOR_SCROLL_AS_NVDA === "1") {
    const { timeout } = test.info();      // 0: none, and none is set
    if (timeout) test.setTimeout(timeout + LISTS_CAP_MS);
    const { readListsAsNvda } = await import("@a11ign/foresay");      // only where it is used: a copy of the suite under another config need not resolve the package
    await readListsAsNvda(page, { leaveScrolled: walkedAsSwept(walkStarts.get(address)) });      // the box's sweeps put no strip back before its walk (A11-1149)
  }
  return loadAgainAsTheBoxDid(page, address, process.platform === "linux" ? walkStarts.get(address) : undefined);
};

// The watch of the page (left.ts) ends at the walk's last Tab. Here and not in walk.ts, which production_exam.sh takes from an earlier commit for its old-walk side; above the constants, as the rest of this is.
const tabThrough = async (page: BrowserPage) => {
  const walk = await pressTabs(page);
  stopWatching();
  return walk;
};

// A keyboard walk of a real page, as a team's end-to-end test might do it: open it, Tab through it as far as the fleet's walk may (./walk.ts), press Escape, and type into the first text field.
// The steps are the ones the fleet's focus probes take (screenreader-worker `probeFocusOrder`, `probeDialogEscape`, `probeTypedFeedback`, read at 5cfcc5a; the table is in
// results/agreement/rule.md), written as plain Playwright. Nothing here knows about a screen reader.
const TYPED = "123456";

for (const { address } of pages) {
  test(`keyboard walk of ${address}`, async ({ page: first }) => {
    const { page: opened, opens } = await openPage(first, address);      // a second page where the browser crashed on the load (A11-868)
    await test.info().attach("test-opens.json", { body: JSON.stringify({ opens }), contentType: "application/json" });
    await asCaptured(opened);      // calmed, and one Escape sent, as the fleet has done before it reads (as-captured.ts, A11-865)
    await scrollThrough(opened);      // the page drawn all the way down before the load goes quiet (settle.ts, A11-761)
    await readSideways(opened);
    await opened.waitForTimeout(2500);
    const page = await loadAgain(opened, address);      // where the box did (walk-start.ts, A11-991)
    await startWhereBoxDid(page, address);      // scrolled to where the box's walk was (walk-start.ts, A11-971)
    await startAtDocumentStart(page);

    const { stops, ended } = await tabThrough(page);
    // What the test itself did, so that a report that is shorter than the walk can be read against it (A11-623): the stops it saw, and what ended the walk.
    // A walk in which no Tab moved the focus goes on: the fleet's probes still press Escape and type (A11-902). It is said here, so that it is not silent.
    const noStop = !stops.some(Boolean);
    await test.info().attach("test-walk.json", { body: JSON.stringify({ stops, ended, noStop }), contentType: "application/json" });
    if (noStop) console.warn(`keyboard walk of ${address}: no Tab moved the focus off the body, and the walk goes on to Escape and typing`);

    await page.keyboard.press("Escape");
    await page.keyboard.press("Escape");

    const field = await walkField(page);
    const reach = await reachField(field);
    await test.info().attach("test-field.json", { body: JSON.stringify(reach), contentType: "application/json" });
    if (reach.reached !== "none") await typeInto(field, TYPED);
  });
}
