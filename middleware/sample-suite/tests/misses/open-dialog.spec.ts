import { test, expect } from "@playwright/test";

// A11-582: a page that has a dialog open as it loads, as a cookie banner is. The dialog's sweep and the load's are of one tree, and the load's was dropped as already made: a reader of the load's sweep found nothing on the page.
test("a page with a consent dialog already open is tabbed into", async ({ page }) => {
  await page.goto("/misses/open-dialog.html");
  await page.keyboard.press("Tab");
  await expect(page.getByRole("button", { name: "Accept all cookies" })).toBeFocused();
  await page.waitForTimeout(300);
});
