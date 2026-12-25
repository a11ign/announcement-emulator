import { readFileSync } from "node:fs";
import process from "node:process";
import { test, type Page as BrowserPage } from "@playwright/test";
import { tabThrough } from "./walk.ts";
import { asCaptured } from "./as-captured.ts";
import { restAtEnd, scrollThrough } from "./settle.ts";
import { readThrough } from "./read-through.ts";
import { TURNING_CAP_MS, waitForTurning, watchTimers } from "./turning.ts";
import { startAtDocumentStart } from "./start.ts";
import { openPage } from "./open.ts";
import { reachField, typeInto, walkField } from "./field.ts";
import { TAB_LIMIT_MB, watchMemory, type MemoryProbe } from "./memory.ts";

// The pages are the ones of ./pages.json, or of the file CORPUS_PAGES names: a list of `{ address }`, or select_pages.py's output (its `sample`). The steps below do not depend on which.
// A page may carry the `viewport` its fleet records say it was captured in (agreement/capture_viewport.py, A11-644): it is read at that size. One that carries none is read at the project's, which is Foresay's own default, the fleet's.
type Page = { address: string; viewport?: { width: number; height: number } };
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
  memory = await watchMemory({ browser, context, info, address: info.title.slice(TITLE.length), limitMb });
});
test.afterEach(() => memory?.finish());

// Before the load goes quiet the page is put as the fleet sweeps it: on a page that turns, what scrolls sideways is read through (read-through.ts) and the page is waited for until it rests (turning.ts; both A11-935),
// and the page is then left scrolled to its end (settle.ts, A11-972). Above the constants, as the viewport is: from there on the structure and large projects take the walk, and they do none of this.
// The time the wait may take is added to the test's own.
test.beforeEach(({ context }) => watchTimers(context));
const leaveAsSwept = async (page: BrowserPage) => {
  await readThrough(page);
  const { timeout } = test.info();      // 0: none, and none is set
  if (timeout) test.setTimeout(timeout + TURNING_CAP_MS);
  await waitForTurning(page);
  await restAtEnd(page);      // last, and nothing scrolls back before the first Tab: the load is swept there
};

// A keyboard walk of a real page, as a team's end-to-end test might do it: open it, Tab through it as far as the fleet's walk may (./walk.ts), press Escape, and type into the first text field.
// The steps are the ones the fleet's focus probes take (screenreader-worker `probeFocusOrder`, `probeDialogEscape`, `probeTypedFeedback`, read at 5cfcc5a; the table is in
// results/agreement/rule.md), written as plain Playwright. Nothing here knows about a screen reader.
const TYPED = "123456";

for (const { address } of pages) {
  test(`keyboard walk of ${address}`, async ({ page: first }) => {
    const { page, opens } = await openPage(first, address);      // a second page where the browser crashed on the load (A11-868)
    await test.info().attach("test-opens.json", { body: JSON.stringify({ opens }), contentType: "application/json" });
    await asCaptured(page);      // calmed, and one Escape sent, as the fleet has done before it reads (as-captured.ts, A11-865)
    await scrollThrough(page);      // the page drawn all the way down before the load goes quiet (settle.ts, A11-761)
    await leaveAsSwept(page);
    await page.waitForTimeout(2500);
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
