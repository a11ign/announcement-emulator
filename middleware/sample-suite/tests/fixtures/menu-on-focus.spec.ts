import { expect, test } from "@playwright/test";

import { tabThrough } from "../corpus/walk.ts";

// The corpus walk, on a made-up page whose submenu opens 200 ms after its link takes the focus (A11-875): a walk that tabs on sooner passes the menu by.
test("the walk takes the links of a submenu that opens a moment after its link has the focus", async ({ page }) => {
  test.setTimeout(120_000);      // 160 Tabs at the walk's pace are 48 seconds of waiting
  await page.goto("/menu-on-focus.html");
  await page.evaluate(() => (document.activeElement as HTMLElement | null)?.blur());
  const { stops } = await tabThrough(page);
  expect(stops.slice(0, 5)).toEqual(["A#:Home", "A#:Books", "A#:All Fiction", "A#:Mystery", "A#:Kids"]);
});
