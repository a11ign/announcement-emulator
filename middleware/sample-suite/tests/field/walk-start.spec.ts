import { fileURLToPath } from "node:url";

import { expect, type Page, test } from "@playwright/test";

import { holdKeysFromThePage, startAtDocumentStart } from "../corpus/start.ts";
import { tabThrough } from "../corpus/walk.ts";

// A11-718: where the walk's first Tab lands on a page whose editor takes the focus on load. npx playwright test --config playwright.plain.config.ts --project=field
test.beforeEach(({ context }) => holdKeysFromThePage(context));
test.beforeEach(async ({ page }) => {
  await page.route("**/field/walk-start.html", (route) => route.fulfill({ path: fileURLToPath(new URL("../../pages/field/walk-start.html", import.meta.url)) }));
  await page.goto("/field/walk-start.html");
  await expect(page.locator("#editor")).toBeFocused();
});

const blur = (page: Page) => page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur());

test("a blur alone leaves the walk inside the editor's ring (the cause)", async ({ page }) => {
  await blur(page);
  await page.keyboard.press("Tab");

  expect(await page.evaluate(() => document.activeElement?.id)).toBe("settings");
});

test("after startAtDocumentStart the first stop is the page's first link, then the rest in document order", async ({ page }) => {
  test.setTimeout(120_000);      // 160 Tabs at the walk's pace are 48 seconds of waiting
  await startAtDocumentStart(page);

  const { stops } = await tabThrough(page);

  expect(stops.slice(0, 6)).toEqual(["A#home:Home", "A#docs:Docs", "BUTTON#run:Run", "BUTTON#save:Save", "TEXTAREA#editor:", "BUTTON#settings:Settings"]);
});

test("startAtDocumentStart leaves the page's own DOM and the scroll as it was", async ({ page }) => {
  const before = await page.evaluate(() => ({ html: document.body.innerHTML, y: scrollY }));

  await startAtDocumentStart(page);

  expect(await page.evaluate(() => ({ html: document.body.innerHTML, y: scrollY }))).toEqual(before);
  expect(await page.evaluate(() => document.activeElement === document.body)).toBe(true);
});

test("a document with no body is left alone, not thrown at", async ({ page }) => {
  await page.goto("data:image/svg+xml,<svg xmlns='http://www.w3.org/2000/svg'/>");
  expect(await page.evaluate(() => document.body)).toBeNull();

  await startAtDocumentStart(page);
});
