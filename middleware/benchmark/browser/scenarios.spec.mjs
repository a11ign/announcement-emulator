/**
 * The tests of one case, named by `BENCH_CASE` (A11-1202). An ordinary Playwright test: nothing here knows of Foresay.
 */
import { expect, test } from "@playwright/test";

import { BROWSER_CASES } from "./cases.mjs";

const name = process.env.BENCH_CASE;
const made = BROWSER_CASES[name];

for (let nth = 0; nth < made.tests; nth += 1) {
  test(`${name}, test ${nth + 1}`, async ({ page }) => {
    await made.run(page, nth);
    await expect(page.locator("body")).toBeAttached();
  });
}
