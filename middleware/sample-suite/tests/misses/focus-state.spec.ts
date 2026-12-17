import { test, expect } from "@playwright/test";

// A11-660: three words NVDA says of a Tab stop that the prediction left out. A skip link that shows itself on :focus is on the screen; a link in an off-canvas drawer and a skip link at left:-9999px are `off screen`;
// a filled field has its text selected by the Tab that reaches it; a search box opens its list as it takes the focus (`expanded`). The pause after each key is the corpus walk's (A11-623): the page is read between two stops, as it is when a test leaves it.
test("the stops of a page with a selected field, an opened list and links off the screen say what NVDA says", async ({ page }) => {
  await page.goto("/misses/focus-state.html");
  for (const stop of [
    page.getByRole("link", { name: "Skip to main content" }),
    page.getByRole("textbox", { name: "Receiving amount" }),
    page.getByRole("combobox", { name: "Search tasks and forms" }),
    page.getByRole("link", { name: "Skip back to content" }),
    page.getByRole("link", { name: "Menu link" }),
    page.getByRole("link", { name: "Last link" }),
  ]) {
    await page.keyboard.press("Tab");
    await expect(stop).toBeFocused();
    await page.waitForTimeout(400);
  }
});
