import { expect, test } from "@playwright/test";

import { asCaptured } from "../corpus/as-captured.ts";

// Run by window.check.config.ts under the corpus project's own `use` (A11-764): nothing here sets a size, so the page is in the window the project gives it.
test("a page under the corpus project opens in the box's window, 1896 x 988, and is read in 1912 x 948", async ({ page }) => {
  const size = () => page.evaluate(() => [window.innerWidth, window.innerHeight]);
  await page.goto("/index.html");
  expect(await size()).toEqual([1896, 988]);
  await asCaptured(page);
  expect(await size()).toEqual([1912, 948]);
});
