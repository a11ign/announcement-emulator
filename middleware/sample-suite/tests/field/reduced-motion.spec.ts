import { test, expect } from "@playwright/test";

// A11-770 (18501): the fleet's browser reads `prefers-reduced-motion: reduce`, and a page that honours it (Splide starts its autoplay paused, so its toggle says "Start autoplay") reads differently without it.
// npx playwright test --config playwright.plain.config.ts --project=field reduced-motion
test("the suite's browser prefers reduced motion, as the fleet's does", async ({ page }) => {
  await page.goto("/index.html");

  expect(await page.evaluate(() => matchMedia("(prefers-reduced-motion: reduce)").matches)).toBe(true);
  expect(await page.evaluate(() => matchMedia("(prefers-reduced-motion: no-preference)").matches)).toBe(false);
});
