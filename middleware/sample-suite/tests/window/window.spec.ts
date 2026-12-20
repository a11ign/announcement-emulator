import { test, expect } from "@playwright/test";

// Run by window.check.config.ts under the corpus project's own `use` (A11-764): nothing here sets a size, so the page is in the window the project gives it.
test("a page opened under the corpus project is in the fleet's window, innerWidth 1904 x innerHeight 1041", async ({ page }) => {
  await page.goto("/index.html");
  expect(await page.evaluate(() => [window.innerWidth, window.innerHeight])).toEqual([1904, 1041]);
});
