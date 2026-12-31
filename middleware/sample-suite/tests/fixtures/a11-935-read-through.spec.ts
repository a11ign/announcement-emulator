import { expect, test } from "@playwright/test";

import { MAX_PIECES, readThrough } from "../corpus/read-through.ts";
import { watchTimers } from "../corpus/turning.ts";

test.beforeEach(({ context }) => watchTimers(context));

// The read-through of what scrolls sideways (A11-935): a strip that stops its turning when it is scrolled is stopped, as the fleet's read-through leaves it, and nothing else of the page is changed.
test("a strip whose edge cuts an item is moved on by one view, and nothing else is moved", async ({ page }) => {
  await page.goto("/a11-972/strips-turning.html");
  await expect(page.getByRole("button")).toHaveText("Pause carousel");
  expect(await readThrough(page)).toBe(2);
  await expect(page.getByRole("button")).toHaveText("Play carousel");
  const scrolled = await page.evaluate(() => ["turning", "right-to-left", "one-a-view", "unclipped", "wrapper", "hidden-from-readers", "both"].map((id) => [id, document.getElementById(id)!.scrollLeft, document.getElementById(id)!.scrollTop]));
  expect(scrolled).toEqual([["turning", 300, 0], ["right-to-left", -300, 0], ["one-a-view", 0, 0], ["unclipped", 0, 0], ["wrapper", 0, 0], ["hidden-from-readers", 0, 0], ["both", 0, 0]]);
  // the strip is far down the page: the page itself is not scrolled, and no focus moves
  expect(await page.evaluate(() => [window.scrollY, document.activeElement === document.body])).toEqual([0, true]);
});

// A11-972: a page with no repeating timer is at rest, and its strips are where the boxes read them.
test("a strip is left alone on a page with no repeating timer", async ({ page }) => {
  await page.goto("/a11-935/strips.html");
  expect(await readThrough(page)).toBe(0);
  await expect(page.getByRole("button")).toHaveText("Pause carousel");
  expect(await page.evaluate(() => document.getElementById("turning")!.scrollLeft)).toBe(0);
});

// A strip is looked through to a cap: what its edge cuts is found among its first MAX_PIECES pieces, and not past them.
for (const [name, before, moved] of [["the last piece looked at", MAX_PIECES - 1, 1], ["one past the cap", MAX_PIECES, 0]] as const) {
  test(`a strip whose edge cuts ${name} is moved ${moved} time(s)`, async ({ page }) => {
    await page.goto("/a11-972/strips-turning.html");
    await page.setContent(`<div style="width:300px;overflow-x:auto;white-space:nowrap;font-size:0">${'<span style="display:inline-block;width:2px;overflow:hidden;font-size:10px">a</span>'.repeat(before)}<p style="display:inline-block;width:200px;font-size:10px">Cut</p></div>`);
    expect(await readThrough(page)).toBe(moved);
  });
}
