import { expect, type Page, test } from "@playwright/test";

import { asCaptured, CALM_STYLE_ID } from "../corpus/as-captured.ts";

/** The state the walk reads a page in (A11-865): what the fleet does to it before it reads. */
const open = async (page: Page) => { await page.goto("/as-captured.html"); };

test("a submenu that fades out on blur does not take the next Tab", async ({ page }) => {
  await open(page);
  await asCaptured(page);
  await page.locator("#top").focus();
  await page.keyboard.press("Tab");      // the submenu is hidden as its link loses the focus, so the link Chromium picked can no longer take it
  await expect(page.locator("#sub")).not.toBeFocused();
  await page.keyboard.press("Tab");
  await expect(page.locator("#after")).toBeFocused();
});

test("a drawer whose Escape handler sets aria-expanded has it set", async ({ page }) => {
  await open(page);
  await asCaptured(page);
  await expect(page.locator("#menu")).toHaveAttribute("aria-expanded", "false");
});

test("the page is told one resize, as a box's window is resized after the load", async ({ page }) => {
  await open(page);
  await page.evaluate(() => { addEventListener("resize", () => { document.body.dataset.resizes = `${Number(document.body.dataset.resizes ?? 0) + 1}`; }); });
  await asCaptured(page);
  await expect(page.locator("body")).toHaveAttribute("data-resizes", "1");
});

test("the page's animations are paused", async ({ page }) => {
  await open(page);
  await asCaptured(page);
  expect(await page.evaluate(() => document.getAnimations().map((a) => a.playState))).not.toContain("running");
});

for (const [kind, opener] of [["a showModal() dialog", "document.getElementById('modal').showModal()"], ["a visible aria-modal dialog", "document.getElementById('aria').hidden = false"]] as const) {
  test(`no Escape is sent while ${kind} is open`, async ({ page }) => {
    await open(page);
    await page.evaluate(opener);
    await asCaptured(page);
    await expect(page.locator("#menu")).not.toHaveAttribute("aria-expanded");
  });
}

test("a second call adds no second style", async ({ page }) => {
  await open(page);
  await asCaptured(page);
  await asCaptured(page);
  await expect(page.locator(`#${CALM_STYLE_ID}`)).toHaveCount(1);
});

// The page is calmed when the box calms it, once its load has settled (A11-1129), and not at the load.
test("a button that grows in after the load has its full size, and an endless animation is paused", async ({ page }) => {
  await page.goto("/a11-1129/entry-animation.html");
  await asCaptured(page);
  expect(await page.locator("#grows").boundingBox()).toMatchObject({ width: 75, height: 75 });
  expect(await page.evaluate(() => document.getElementById("spinner")!.getAnimations().map((a) => a.playState))).toEqual(["paused"]);
});

test("a page that is still adding links is calmed once it has stopped", async ({ page }) => {
  await page.route("**/adding.html", (route) => route.fulfill({ contentType: "text/html", body: `<!doctype html><title>Adding</title><body><script>let n = 0; const add = setInterval(() => { document.body.insertAdjacentHTML("beforeend", "<a href=#>more</a>"); if (++n === 15) clearInterval(add); }, 100);</script>` }));
  await page.goto("/adding.html");
  await asCaptured(page);
  await expect(page.locator("a")).toHaveCount(15, { timeout: 1 });
});
