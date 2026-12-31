import { expect, type Page, test } from "@playwright/test";

/** A11-962: a video that cannot be played has the browser's own notice for a name on the fleet, and Chromium 160 no longer gives it: the runtime puts it back (runtime/media_notice.py). */
const failed = (page: Page) => page.evaluate(() => [...document.querySelectorAll<HTMLMediaElement>("video, audio")].filter((m) => m.preload !== "none").every((m) => m.networkState === m.NETWORK_NO_SOURCE || (m.networkState === m.NETWORK_EMPTY && !m.getAttribute("src"))));

test("links that hold videos which cannot be played", async ({ page }) => {
  await page.route("**/refused.mp4", (route) => route.abort("connectionrefused"));
  await page.goto("/misses/failed-media.html");
  await expect.poll(() => failed(page)).toBe(true);
  for (let presses = 0; presses < 40; presses++) {
    await page.keyboard.press("Tab");
    if (await page.getByRole("button", { name: "Try the last video" }).evaluate((b) => b === document.activeElement)) break;
  }
  await expect(page.getByRole("button", { name: "Try the last video" })).toBeFocused();
  // the last video fails only now, after the page was read
  await page.keyboard.press("Enter");
  await expect.poll(() => page.locator("#later").evaluate((v: HTMLVideoElement) => v.networkState)).toBe(3);
  await page.keyboard.press("Shift+Tab");
  await expect(page.locator('a[href="#later"]')).toBeFocused();
});
