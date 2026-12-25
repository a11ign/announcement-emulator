import { test, expect } from "@playwright/test";

// A11-960: a native `<article tabindex="0">` is a Tab stop. NVDA takes it for a document and says nothing as it gets there in browse mode, but NVDA+Tab, which is what the fleet's focus probe records for each Tab,
// reads it ("<name>, document, focused, read only, 1 of 3, ￼"), so the walk has a stop there.
test("the Tab stops of a page of focusable articles", async ({ page }) => {
  await page.goto("/misses/focusable-articles.html");
  // the first Tab waits for the runtime to have the page: pressed at once, its focus is already in the first tree and no event tells of it
  await page.waitForTimeout(1000);
  const stops = ["Drawing from life", "Drawing details", "Glazing pots", "Glazing details", "Carving spoons", "Carving details", "Binding books", "Binding details"]
    .map((name) => page.getByRole(name.endsWith("details") ? "link" : "article", { name }));
  // Tabs at a person's pace: the runtime asks the browser which node each move was, and a test that ends the moment it has pressed the last Tab closes the page first
  for (const stop of stops) {
    await page.keyboard.press("Tab");
    await expect(stop).toBeFocused();
    await page.waitForTimeout(500);
  }
});
