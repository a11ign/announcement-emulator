import { test, expect } from "@playwright/test";

import { walkPast } from "./late-dialog-walk.ts";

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
