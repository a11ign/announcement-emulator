import { test, expect } from "@playwright/test";
import { scrollThrough } from "../corpus/settle.ts";

// The scroll pass before the walk (A11-761): a page that draws its lower part on scroll is drawn when the pass is done, and the page is back at the top.
test("the scroll pass draws a page that renders on scroll, and puts it back at the top", async ({ page }) => {
  await page.goto("/lazy-on-scroll.html");
  await expect(page.locator("#third")).toHaveCount(0);
  const steps = await scrollThrough(page);
  await expect(page.locator("#third")).toHaveCount(1);
  expect(await page.evaluate(() => window.scrollY)).toBe(0);
  expect(steps).toBeGreaterThan(1);
  expect(steps).toBeLessThan(40);
});
