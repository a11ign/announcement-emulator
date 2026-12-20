import { test, expect, type Page } from "@playwright/test";

// A11-742: a page's own dialog that opens AFTER load, partway through a Tab walk. Each page opens it 1.5 s after load. The walk is paced as the corpus walk is (screenreader-worker's A11-743 test does the same): three
// presses, then wait (bounded at 5 s) for the dialog, then press on, so the dialog opens at step 3 whatever the machine's speed. The assertions are of the page; what the middleware reports of it is held by check-report.mjs.
async function walkPast(page: Page, url: string, opens: () => Promise<unknown>, after = 3) {
  await page.goto(url);
  for (let i = 0; i < 3; i++) { await page.keyboard.press("Tab"); await page.waitForTimeout(100); }
  await opens();
  for (let i = 0; i < after; i++) { await page.keyboard.press("Tab"); await page.waitForTimeout(150); }
  await page.waitForTimeout(300);
}

test("a modal dialog that opens by itself after the third Tab holds the focus", async ({ page }) => {
  await walkPast(page, "/late-dialog/modal-dialog.html", () => page.locator("dialog[open]").waitFor({ timeout: 5000 }));
  await expect(page.locator("dialog button, dialog input").first()).toBeVisible();
  expect(await page.evaluate(() => !!document.activeElement?.closest("dialog"))).toBe(true);
});

test("a trapped aria-modal dialog that opens after the third Tab cycles Tab inside it", async ({ page }) => {
  await walkPast(page, "/late-dialog/aria-modal-dialog.html", () => page.locator("[role=dialog]").waitFor({ timeout: 5000 }), 4);
  expect(await page.evaluate(() => !!document.activeElement?.closest("[role=dialog]"))).toBe(true);
  await page.getByRole("button", { name: "Close" }).click();
  await expect(page.locator("[role=dialog]")).toHaveCount(0);
});

test("an aria-modal element that is no dialog opens after the third Tab", async ({ page }) => {
  await walkPast(page, "/late-dialog/aria-modal-only.html", () => page.locator("[aria-modal=true]").waitFor({ timeout: 5000 }));
});

test("a dialog that is not modal opens after the third Tab and takes no focus", async ({ page }) => {
  await walkPast(page, "/late-dialog/non-modal-dialog.html", () => page.locator("[role=dialog]").waitFor({ timeout: 5000 }));
  expect(await page.evaluate(() => !!document.activeElement?.closest("[role=dialog]"))).toBe(false);
});

test("a confirm box that opens after the third Tab is dismissed", async ({ page }) => {
  let seen = "";
  page.on("dialog", (d) => { seen = d.type(); void d.dismiss(); });
  await walkPast(page, "/late-dialog/native-confirm.html", () => expect.poll(() => seen, { timeout: 5000 }).toBe("confirm"));
});

test("a full-viewport frame from another site takes the focus after the third Tab", async ({ page }) => {
  await walkPast(page, "/late-dialog/frame-overlay.html", () => page.locator("iframe#overlay").waitFor({ timeout: 5000 }), 4);
  expect(await page.evaluate(() => document.activeElement?.id)).toBe("overlay");
  expect(page.frames().length).toBe(2);
  expect(await page.evaluate(() => document.querySelector<HTMLIFrameElement>("iframe#overlay")!.contentDocument)).toBeNull();      // another site's document: the page cannot read it, so what the middleware says of it is the frame's
});
