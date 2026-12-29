import { test, expect } from "@playwright/test";
import { scrollThrough } from "../corpus/settle.ts";
import { openPage } from "../corpus/open.ts";

// The scroll pass before the walk (A11-761): a page that draws its lower part on scroll is drawn when the pass is done, and the page is back at the top.
test("the scroll pass draws a page that renders on scroll, and puts it back at the top", async ({ page }) => {
  await page.goto("/lazy-on-scroll.html");
  await expect(page.locator("#third")).toHaveCount(0);
  const steps = await scrollThrough(page);
  await expect(page.locator("#third")).toHaveCount(1);
  expect(await page.evaluate(() => window.scrollY)).toBe(0);
  expect(steps).toBeGreaterThan(1);
  expect(steps).toBeLessThan(40);
});

// The wait for a page that is drawn again after it emptied what it was sent with (A11-875).
const elements = () => document.getElementsByTagName("*").length;

test("the scroll pass waits for a page that emptied itself to be drawn again", async ({ page }) => {
  await openPage(page, "/redrawn-late.html");
  await expect(page.locator("#last")).toHaveCount(0);
  await scrollThrough(page);
  await expect(page.locator("#last")).toHaveCount(1, { timeout: 1 });
  expect(await page.evaluate(() => window.scrollY)).toBe(0);
});

test("a page that stays short is waited for up to the cap and no longer", async ({ page }) => {
  await openPage(page, "/redrawn-late.html?never");
  const began = Date.now();
  await scrollThrough(page, { redrawCapMs: 2000 });
  expect(Date.now() - began).toBeGreaterThanOrEqual(2000);
  expect(Date.now() - began).toBeLessThan(10_000);
});

test("a page that holds what it was sent with is not waited for, though a noscript of it was sent with elements", async ({ page }) => {
  await page.route("**/whole.html", (route) => route.fulfill({ contentType: "text/html", body: `<!doctype html><title>Whole</title><body><h1>Whole</h1><noscript>${"<p>no script</p>".repeat(20)}</noscript></body>` }));
  await openPage(page, "/whole.html");
  expect(await page.evaluate(elements)).toBeLessThan(10);
  const began = Date.now();
  await scrollThrough(page);
  expect(Date.now() - began).toBeLessThan(10_000);
});
