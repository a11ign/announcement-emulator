import { expect, test } from "@playwright/test";

import { reachField } from "../corpus/field.ts";
import { tabThrough } from "../corpus/walk.ts";
import { pages } from "./pages.ts";

/**
 * A11-583: the keyboard walk of ../corpus/corpus.spec.ts on a page whose banner the team's test has already dismissed (./dismiss.setup.ts), so that the passive browser and the fleet's hold the banner in the same state.
 * The Tab walk is the corpus project's (../corpus/walk.ts), so that the two cannot differ.
 */
const TYPED = "123456";
const TEXT_FIELD = 'input:not([type]), input[type="text"], input[type="search"], input[type="email"], input[type="url"], input[type="tel"], input[type="number"], textarea';

for (const { address, button } of pages) {
  test(`keyboard walk of ${address}`, async ({ page }, testInfo) => {
    await page.goto(address, { waitUntil: "load" });
    await page.waitForTimeout(2500);
    await expect(page.getByRole("button", { name: button, exact: true })).toBeHidden();
    // what agreement/measure.py reads the passive side's banner state from, when the tree has no banner left to tell of; said only once the banner is seen to be gone
    await testInfo.attach("banner-dismissed.json", { body: JSON.stringify({ button }), contentType: "application/json" });
    await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur());

    const { stops, ended } = await tabThrough(page);
    // What the test itself did, so that a report that is shorter than the walk can be read against it (A11-623): the stops it saw, and what ended the walk.
    await testInfo.attach("test-walk.json", { body: JSON.stringify({ stops, ended }), contentType: "application/json" });
    expect(stops.filter(Boolean).length).toBeGreaterThan(0);

    await page.keyboard.press("Escape");
    await page.keyboard.press("Escape");

    const field = page.locator(TEXT_FIELD).filter({ visible: true }).first();
    const reach = await reachField(field);
    await testInfo.attach("test-field.json", { body: JSON.stringify(reach), contentType: "application/json" });
    if (reach.reached === "none") {
      return;
    }

    await page.keyboard.type(TYPED);
    await expect(field).toHaveValue(new RegExp(TYPED));
  });
}
