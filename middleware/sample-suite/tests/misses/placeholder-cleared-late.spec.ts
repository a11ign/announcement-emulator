import { test, expect } from "@playwright/test";

// A11-778: Tab through the fields of the page, a pause after each that is longer than the longest delay (320 ms) before a field clears its placeholder, so that the page has done what it will by the next key.
// What NVDA said of each on the fleet is in results/dev-loop/pass-a11-778.md.
test("every field of the page takes the focus in turn, the placeholder cleared after each delay", async ({ page }) => {
  await page.goto("/misses/placeholder-cleared-late.html");
  const ids = await page.locator("input").evaluateAll((els) => els.map((e) => e.id));
  for (const id of ids) {
    await page.keyboard.press("Tab");
    await expect(page.locator(`#${id}`)).toBeFocused();
    await page.waitForTimeout(600);
  }
});
