import { test, expect } from "@playwright/test";
import { holdKeysFromThePage, startAtDocumentStart } from "../corpus/start.ts";
import { scrollToWalkStart } from "../corpus/walk-start.ts";

// The corpus walk starts where the box's walk did (A11-971).
test.beforeEach(({ context }) => holdKeysFromThePage(context));

for (const [walkStart, first, scrollY] of [[{ scrollY: 1500 }, "Apply", 1500], [{ scrollY: 0 }, "First link of the page", 0], [undefined, "First link of the page", 0]] as const) {
  test(`with walkStart ${JSON.stringify(walkStart)} the first Tab reaches ${first}`, async ({ page }) => {
    await page.goto("/a11-971/scrolled-header.html");
    await scrollToWalkStart(page, walkStart);
    expect(await page.evaluate(() => window.scrollY)).toBe(scrollY);
    await startAtDocumentStart(page);
    await page.keyboard.press("Tab");
    await expect(page.locator(":focus")).toHaveText(first);
  });
}

test("a page that puts itself back at the top is given up, not scrolled for ever", async ({ page }) => {
  await page.goto("/a11-971/scrolled-header.html");
  await page.evaluate(() => addEventListener("scroll", () => window.scrollTo(0, 0)));
  await scrollToWalkStart(page, { scrollY: 2000 });
  expect(await page.evaluate(() => window.scrollY)).toBe(0);
});

test("a page too short for the place is left at its end", async ({ page }) => {
  await page.goto("/a11-971/scrolled-header.html");
  await scrollToWalkStart(page, { scrollY: 100_000 });
  expect(await page.evaluate(() => Math.ceil(window.scrollY + window.innerHeight) >= document.documentElement.scrollHeight)).toBe(true);
});
