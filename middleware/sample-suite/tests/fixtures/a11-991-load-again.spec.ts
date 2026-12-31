import { expect, type Page, test } from "@playwright/test";

import { scrollThrough } from "../corpus/settle.ts";
import { LOAD_AGAIN_CAP_MS, loadAgainAsTheBoxDid } from "../corpus/walk-start.ts";

/** The corpus walk loads a feed again before its Tab walk where the box did (A11-991). */
const results = (page: Page) => page.getByRole("link", { name: /^Result \d+$/ });

for (const [walkStart, held] of [[{ loadAgain: true, scrollY: 0 }, 10], [{ scrollY: 0 }, 20], [undefined, 20]] as const) {
  test(`a feed holds ${held} results for the walk where walkStart is ${JSON.stringify(walkStart)}`, async ({ page }) => {
    await page.goto("/a11-991/feed.html");
    await scrollThrough(page);
    await expect(results(page)).toHaveCount(20);
    const walked = await loadAgainAsTheBoxDid(page, "/a11-991/feed.html", walkStart);
    await expect(results(walked)).toHaveCount(held, { timeout: 1 });
    expect(await walked.evaluate(() => window.scrollY)).toBe(0);
  });
}

test("a feed whose address has a fragment is loaded again too, and the test is given the time for it", async ({ page }) => {
  const address = "/a11-991/feed.html#top";
  await page.goto(address);
  await scrollThrough(page);
  await expect(results(page)).toHaveCount(20);
  const { timeout } = test.info();
  const walked = await loadAgainAsTheBoxDid(page, address, { loadAgain: true, scrollY: 0 });
  await expect(results(walked)).toHaveCount(10, { timeout: 1 });
  expect(test.info().timeout).toBe(timeout + LOAD_AGAIN_CAP_MS);
});
