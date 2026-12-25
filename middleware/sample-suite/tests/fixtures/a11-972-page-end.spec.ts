import { test, expect } from "@playwright/test";
import { restAtEnd } from "../corpus/settle.ts";
import { startAtDocumentStart } from "../corpus/start.ts";

// The corpus walk leaves a page at its end, where the fleet's sweeps find it (A11-972). That the walk itself does so is in ../field/a11-972-corpus-page-end.spec.ts.
test("a page is left at its end, showing what it shows there, and the first Tab still goes to the first control", async ({ page }) => {
  await page.goto("/a11-972/page-end.html");
  await expect(page.getByText("Shown at the end only")).toBeHidden();
  await restAtEnd(page);
  await expect(page.getByText("Shown at the end only")).toBeVisible();
  expect(await page.evaluate(() => window.scrollY + window.innerHeight === document.documentElement.scrollHeight)).toBe(true);
  await startAtDocumentStart(page);
  await page.keyboard.press("Tab");
  await expect(page.getByRole("button")).toBeFocused();
  await expect(page.getByRole("button")).toBeInViewport();
});

test("a page that fits its window is not scrolled", async ({ page }) => {
  await page.goto("/a11-972/fits.html");
  await restAtEnd(page);
  await page.evaluate(() => new Promise((drawn) => requestAnimationFrame(() => requestAnimationFrame(drawn))));      // a scroll is heard at the next frame
  expect(await page.evaluate(() => [window.scrollY, (window as unknown as { scrolls: number }).scrolls])).toEqual([0, 0]);
});
