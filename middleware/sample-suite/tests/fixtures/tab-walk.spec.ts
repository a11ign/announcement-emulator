import { test, expect } from "@playwright/test";
import { tabThrough } from "../corpus/walk.ts";

// The corpus walk, on a made-up page that does nothing with a Tab pressed within 80 ms of the one before (A11-623).
test("the walk takes each control of a page that swallows hurried Tabs once, and ends where focus comes round", async ({ page }) => {
  await page.goto("/swallowed-tab.html");
  await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur());
  const { stops, ended } = await tabThrough(page);
  const notices = ["one", "two", "three", "four", "five", "six"].map((n) => `A#:Notice ${n}`);
  expect(stops).toEqual([...notices, "", ...notices.slice(0, 3)]);      // past the last link the focus leaves the page (an empty stop), and then comes round to the first
  expect(ended).toBe("cycled");
});
