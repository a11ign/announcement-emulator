import { expect, test } from "@playwright/test";

import { scrollThrough } from "../corpus/settle.ts";

// The way back up of the scroll pass (A11-902): it is made in steps, so a page that hides its header on a scroll down and shows it on a scroll up has it again when the walk starts.
// The second page is scrolled to its bottom in one step: the way back stops partway all the same.
for (const [length, address] of [["a long page", "/a11-902-menu-hides-on-scroll.html"], ["a page one step long", "/a11-902-menu-hides-on-scroll.html?short"]]) {
  test(`a header that hides on a scroll down is there after the scroll pass of ${length}`, async ({ page }) => {
    await page.goto(address);
    await expect(page.getByRole("link", { name: "Menu link" })).toBeVisible();
    await scrollThrough(page);
    await expect(page.getByRole("link", { name: "Menu link" })).toBeVisible({ timeout: 1 });
    expect(await page.evaluate(() => window.scrollY)).toBe(0);
  });
}

test("the scroll pass ends once the page says its last scroll has", async ({ page }) => {
  await page.goto("/a11-902-menu-hides-on-scroll.html");
  await page.evaluate(SETTLE_LATE);
  await scrollThrough(page);
  expect(await page.evaluate(() => document.title)).toBe("settled");
});

/** In the page: a scroll to the top says it has ended only a while after, as a smooth one does. */
const SETTLE_LATE = `(() => {
  const scroll = window.scrollTo.bind(window);
  window.scrollTo = (left, top) => {
    scroll(left, top);
    if (top === 0) return new Promise((resolve) => setTimeout(() => { document.title = "settled"; resolve(); }, 500));
  };
})()`;
