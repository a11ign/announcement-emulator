import { test, expect } from "@playwright/test";
import { scrollThrough } from "../corpus/settle.ts";

// The way back up of the scroll pass (A11-902): it is made in steps, so a page that hides its header on a scroll down and shows it on a scroll up has it again when the walk starts.
test("a header that hides on a scroll down is there after the scroll pass", async ({ page }) => {
  await page.goto("/a11-902-menu-hides-on-scroll.html");
  await expect(page.getByRole("link", { name: "Menu link" })).toBeVisible();
  await scrollThrough(page);
  await expect(page.getByRole("link", { name: "Menu link" })).toBeVisible({ timeout: 1 });
  expect(await page.evaluate(() => window.scrollY)).toBe(0);
});
