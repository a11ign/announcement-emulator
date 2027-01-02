import { test } from "@playwright/test";

import { asCaptured } from "../corpus/as-captured.ts";
import { reachField, typeInto, walkField } from "../corpus/field.ts";
import { openPage } from "../corpus/open.ts";
import { scrollThrough } from "../corpus/settle.ts";
import { holdKeysFromThePage, startAtDocumentStart } from "../corpus/start.ts";
import { tabThrough } from "../corpus/walk.ts";
import type { InOneStep, LoadAgain, LoadAgainIfLeft, ReadSideways, StartWhereBoxDid } from "./large.types.ts";
import pages from "./pages.json" with { type: "json" };

const readSideways: ReadSideways = async () => {};      // this measurement keeps its walk: no strip is read through (../corpus/corpus.spec.ts, A11-935)
const startWhereBoxDid: StartWhereBoxDid = async () => {};      // and it walks from the top (A11-971)
const loadAgain: LoadAgain = async (page) => page;      // nor loads a page again (A11-991)
const loadAgainIfLeft: LoadAgainIfLeft = async (page) => page;
/** This measurement holds no page's clock, so its `walk` is made in no step (A11-228). */
const inOneStep: InOneStep = (walk) => walk();
/** what passes between the read-through and the lists, as in the corpus test */
const LOAD_SETTLE_MS = 2500;
test.beforeEach(({ context }) => holdKeysFromThePage(context));

/**
 * The same keyboard walk as tests/corpus/corpus.spec.ts, on the five pages that the structure measurement left out for their size (A11-229, results/tree-source-structure/rule.md, "The first freeze"): 705 to 1,770 tab stops,
 * for which the middleware predicted nothing. The walk stops at MAX_STOPS, so that a page of 1,770 tab stops is walked as far as one of 160 is. A test holds the body equal to the corpus test's.
 * A keyboard walk of a real page, as a team's end-to-end test might do it: open it, Tab through it as far as the fleet's walk may, press Escape, and type into the first text field.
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
