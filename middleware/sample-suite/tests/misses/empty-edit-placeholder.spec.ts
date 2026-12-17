import { test, expect } from "@playwright/test";

// A11-671: Tab through every empty edit of the page, with a pause after each so that a placeholder a script clears after the focus is gone by the next key. The page's shapes, and what NVDA said of each on the fleet,
// are in results/dev-loop/pass-a11-671-placeholder.md.
test("every empty edit of the page takes the focus in turn", async ({ page }) => {
  await page.goto("/misses/empty-edit-placeholder.html");
  const ids = await page.locator("input, textarea").evaluateAll((els) => els.map((e) => e.id));
  for (const id of ids) {
    await page.keyboard.press("Tab");
    await expect(page.locator(`#${id}`)).toBeFocused();
    await page.waitForTimeout(250);
  }
});
