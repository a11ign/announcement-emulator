import { test, expect } from "@playwright/test";

// A11-622: round three's Tab stops that the prediction said otherwise than NVDA does. A focusable list item is named from its content only while it has the focus (ucas.com), a link the browser
// scrolled to is on the screen when NVDA is told of it, and one it cannot scroll to (left of the page, or in a box fixed beyond the window) is `off screen` (independent.co.uk).
// The pause after each key is the corpus walk's (A11-623): the page is read between two stops, as a test that waits for the page leaves it.
test("the stops of a page with list items named by their content and links off the screen say what NVDA says", async ({ page }) => {
  await page.goto("/misses/round3-tab-stops.html");
  await page.keyboard.press("Tab");
  await expect(page.getByRole("link", { name: "Skip to content" })).toBeFocused();
  await page.waitForTimeout(400);
  // A list item hands the focus to its button 120 ms after it took it (ucas.com's took 256 ms). The browser is asked what it says of the element in that time (`axName`).
  for (const [item, button] of [[0, 0], [1, 1], [2, 2]]) {
    await page.keyboard.press("Tab");
    await page.waitForTimeout(120);
    await page.keyboard.press("Tab");
    await expect(page.getByRole("button", { name: "Favourite this event" }).nth(button)).toBeFocused();
    await page.waitForTimeout(400);
    await page.keyboard.press("Tab");
    await expect(page.getByRole("link").nth(item + 1)).toBeFocused();
    await page.waitForTimeout(400);
  }
  for (const stop of [
    page.getByRole("link", { name: "Latest news" }),
    page.getByRole("link", { name: "Scrolled to link one" }),
    page.getByRole("link", { name: "Scrolled to link two" }),
    page.getByRole("link", { name: "Skip back to the start" }),
    page.getByRole("link", { name: "Menu link" }),
    page.getByRole("link", { name: "Last link" }),
  ]) {
    await page.keyboard.press("Tab");
    await expect(stop).toBeFocused();
    await page.waitForTimeout(400);
  }
});
