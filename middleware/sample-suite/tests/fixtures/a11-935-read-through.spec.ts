import { test, expect } from "@playwright/test";
import { readThrough } from "../corpus/read-through.ts";

// The read-through of what scrolls sideways (A11-935): a strip that stops its turning when it is scrolled is stopped, as the fleet's read-through leaves it, and nothing else of the page is changed.
test("a strip whose edge cuts an item is moved on by one view, and nothing else is moved", async ({ page }) => {
  await page.goto("/a11-935/strips.html");
  await expect(page.getByRole("button")).toHaveText("Pause carousel");
  expect(await readThrough(page)).toBe(2);
  await expect(page.getByRole("button")).toHaveText("Play carousel");
  const scrolled = await page.evaluate(() => ["turning", "right-to-left", "one-a-view", "unclipped", "wrapper", "hidden-from-readers", "both"].map((id) => [id, document.getElementById(id)!.scrollLeft, document.getElementById(id)!.scrollTop]));
  expect(scrolled).toEqual([["turning", 300, 0], ["right-to-left", -300, 0], ["one-a-view", 0, 0], ["unclipped", 0, 0], ["wrapper", 0, 0], ["hidden-from-readers", 0, 0], ["both", 0, 0]]);
  // the strip is far down the page: the page itself is not scrolled, and no focus moves
  expect(await page.evaluate(() => [window.scrollY, document.activeElement === document.body])).toEqual([0, true]);
});
