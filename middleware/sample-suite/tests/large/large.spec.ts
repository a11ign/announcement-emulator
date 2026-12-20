import { test, expect } from "@playwright/test";
import { tabThrough } from "../corpus/walk.ts";
import { scrollThrough } from "../corpus/settle.ts";
import { startAtDocumentStart } from "../corpus/start.ts";
import { reachField } from "../corpus/field.ts";
import pages from "./pages.json" with { type: "json" };

// The same keyboard walk as tests/corpus/corpus.spec.ts, on the five pages that the structure measurement left out for their size (A11-229, results/tree-source-structure/rule.md, "The first freeze"): 705 to 1,770 tab stops,
// for which the middleware predicted nothing. The walk stops at MAX_STOPS, so that a page of 1,770 tab stops is walked as far as one of 160 is. A test holds the body equal to the corpus test's.
// A keyboard walk of a real page, as a team's end-to-end test might do it: open it, Tab through it as far as the fleet's walk may, press Escape, and type into the first text field.
// The steps are the ones the fleet's focus probes take (screenreader-worker `probeFocusOrder`, `probeDialogEscape`, `probeTypedFeedback`, read at 5cfcc5a; the table is in
// results/agreement/rule.md), written as plain Playwright. Nothing here knows about a screen reader.
const TYPED = "123456";
const TEXT_FIELD = 'input:not([type]), input[type="text"], input[type="search"], input[type="email"], input[type="url"], input[type="tel"], input[type="number"], textarea';

for (const { address } of pages) {
  test(`keyboard walk of ${address}`, async ({ page }) => {
    await page.goto(address, { waitUntil: "load" });
    await scrollThrough(page);      // the page drawn all the way down before the load goes quiet (settle.ts, A11-761)
    await page.waitForTimeout(2500);
    await startAtDocumentStart(page);

    const { stops, ended } = await tabThrough(page);
    // What the test itself did, so that a report that is shorter than the walk can be read against it (A11-623): the stops it saw, and what ended the walk.
    await test.info().attach("test-walk.json", { body: JSON.stringify({ stops, ended }), contentType: "application/json" });
    expect(stops.filter(Boolean).length).toBeGreaterThan(0);

    await page.keyboard.press("Escape");
    await page.keyboard.press("Escape");

    const field = page.locator(TEXT_FIELD).filter({ visible: true }).first();
    const reach = await reachField(field);
    await test.info().attach("test-field.json", { body: JSON.stringify(reach), contentType: "application/json" });
    if (reach.reached !== "none") {
      await page.keyboard.type(TYPED);
      await expect(field).toHaveValue(new RegExp(TYPED));
    }
  });
}
