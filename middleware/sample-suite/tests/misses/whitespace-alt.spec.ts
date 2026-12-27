import { test, expect } from "@playwright/test";

// A11-1053: Chromium 160 leaves an image with a white-space `alt` out of its tree, and the fleet's browser does not: the middleware launches the browser with that rule switched off (src/launch.ts).
test("images with a white-space alt in links, a button, headings, a list and landmarks", async ({ page }) => {
  await page.goto("/misses/whitespace-alt.html");
  await expect(page.getByRole("heading", { level: 1 })).toHaveText("Pictures with a white-space alt");
  await page.keyboard.press("Tab");
  await expect(page.locator('a[href="#alone"]')).toBeFocused();
  await page.keyboard.press("Tab");
  await expect(page.locator('a[href="#beside"]')).toBeFocused();
});
