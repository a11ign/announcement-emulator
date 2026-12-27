import { readFileSync } from "node:fs";
import { test, expect, type Page } from "@playwright/test";
import { tabThrough } from "../corpus/walk.ts";

// The corpus walk in an agreement run, on a made-up slider that ignores a focus while it slides (A11-1058): the next Tab waits until the reading of this stop has ended. The reading is the runtime's own page script, put in
// as the runtime puts it, with nothing to hear what it sends.
const pageScript = readFileSync(new URL("../../../runtime/page_script.py", import.meta.url), "utf8");
const LISTENER = /LISTENER = r"""(.*?)"""/s.exec(pageScript)![1]!;

async function walkTheSlider(page: Page, waitForReading: boolean): Promise<string[]> {
  await page.addInitScript({ content: `window.__ae ??= () => {};\n${LISTENER}` });
  await page.goto("/a11-1058-slider.html");
  await tabThrough(page, { waitForReading, tabs: 4 });      // one Tab a slide
  return page.evaluate(() => (window as unknown as { ignored: string[] }).ignored);
}

test("a walk that waits for each stop's reading presses no Tab while the slider slides", async ({ page }) => {
  expect(await walkTheSlider(page, true)).toEqual([]);
});

test("the same slider ignores a Tab of a walk at its own pace", async ({ page }) => {
  expect(await walkTheSlider(page, false)).toEqual(["Slide three"]);
});
