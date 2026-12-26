import { test, expect } from "@playwright/test";

// A11-991: the focus on the third card scrolls the page, and three more cards arrive a moment later. NVDA says the third card as the set was at its focus ("3 of 3"), and the fourth with the set it is in by then ("4 of 6").
test("the Tab stops of a feed that loads more as it scrolls", async ({ page }) => {
  await page.goto("/a11-991/cards.html");
  // the first Tab waits for the runtime to have the page: pressed at once, its focus is already in the first tree and no event tells of it
  await page.waitForTimeout(1000);
  for (const name of ["Drawing from life", "Glazing pots", "Carving spoons", "Binding books"]) {
    await page.keyboard.press("Tab");
    await expect(page.getByRole("article", { name })).toBeFocused();
    await page.waitForTimeout(500);
  }
});
