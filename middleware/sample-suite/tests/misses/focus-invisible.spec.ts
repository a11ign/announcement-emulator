import { expect, type Page, test } from "@playwright/test";

/** The ids of what `page` heard take the focus, in order. The page hides `#timed-1` 40 ms after its focus, so a look at what has the focus now may come too late. */
const heardToFocus = (page: Page) => page.evaluateHandle(() => {
  const ids: string[] = [];
  document.addEventListener("focusin", (event) => { ids.push((event.target as Element).id); }, true);
  return ids;
});

// A11-671: a focused element is never said `invisible` (NVDA drops it for the focus object), whatever its ancestors' visibility. The panels here are hidden until the focus is in them, and close as it leaves, so a tree read after the keys have moved on holds the stop in a hidden panel. The keys are pressed with no pause, as a test does.
test("the stops that move through hidden panels say no `invisible`", async ({ page }) => {
  await page.goto("/misses/focus-invisible.html");
  const focused = await heardToFocus(page);
  for (const id of ["trigger", "panel-1", "panel-2", "panel-3", "panel-4", "brand-trigger", "brand-1", "brand-2", "hidden-container-link"]) {
    await page.keyboard.press("Tab");
    await expect(page.locator(`#${id}`)).toBeFocused();
  }
  await page.keyboard.press("Tab");
  await expect.poll(() => focused.evaluate((ids) => ids.at(-1))).toBe("timed-1");
  await page.keyboard.press("Tab"); // past the last link: the tree is read once more with the timed panel already hidden
  await page.waitForTimeout(500);
});
