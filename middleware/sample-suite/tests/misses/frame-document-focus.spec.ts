import { test, expect } from "@playwright/test";

// A11-627: a frame with nothing in it that can take the focus (an embedded video, an advertisement) takes the focus itself on a Tab. No element of it gets a `focusin` and the page above hears only the `focusout` of the
// control before it, so the move was not told, and the fleet's NVDA+Tab says the frame's document at that stop ("You Tube, document, focused, read only"). A frame that holds a control is not that: the control's own `focusin` tells the move.
test("the Tab stops of a page with a frame that holds nothing to focus", async ({ page }) => {
  await page.goto("/misses/frame-document-focus.html");
  // Tabs at a person's pace: the runtime asks the browser which node each move was, and a test that ends the moment it has pressed the last Tab closes the page first
  for (const stop of [page.getByRole("button", { name: "Before the video" }), page.locator("iframe[title=\"Video player\"]"), page.frameLocator("iframe[title=\"Newsletter\"]").getByRole("button", { name: "Sign up" }), page.getByRole("button", { name: "After the video" })]) {
    await page.keyboard.press("Tab");
    await expect(stop).toBeFocused();
    await page.waitForTimeout(500);
  }
});
