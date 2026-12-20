import { test, expect } from "@playwright/test";
import { MAX_STOPS, tabThrough } from "../corpus/walk.ts";

// The corpus walk, on a made-up page that does nothing with a Tab pressed within 80 ms of the one before (A11-623).
test("the walk takes each control of a page that swallows hurried Tabs once a lap, and goes on to its cap having seen the focus come round", async ({ page }) => {
  test.setTimeout(60_000);      // 160 Tabs at the walk's pace are over 15 seconds of waiting
  await page.goto("/swallowed-tab.html");
  await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur());
  const { stops, ended } = await tabThrough(page);
  const notices = ["one", "two", "three", "four", "five", "six"].map((n) => `A#:Notice ${n}`);
  const lap = [...notices, ""];      // past the last link the focus leaves the page (an empty stop), and then comes round to the first
  expect(stops).toEqual(Array.from({ length: MAX_STOPS }, (_, i) => lap[i % lap.length]));
  expect(ended).toBe("cycled");
});
