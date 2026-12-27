import { readFileSync } from "node:fs";
import { test, expect, type Page } from "@playwright/test";
import { tabThrough } from "../corpus/walk.ts";

// The corpus walk in an agreement run, on a made-up slider that ignores a focus while it slides (A11-1058): the next Tab waits until the reading of this stop has ended. The reading is the runtime's own page script, put in
// as the runtime puts it, with nothing to hear what it sends. It is in `field` and not in `fixtures`: those are also run from a copy of the sample suite alone, which has no runtime beside it.
const pageScript = readFileSync(new URL("../../../runtime/page_script.py", import.meta.url), "utf8");
const LISTENER = /LISTENER = r"""(.*?)"""/s.exec(pageScript)![1]!;

async function walkTheSlider(page: Page, { waitForReading, holdSlides = false }: { waitForReading: boolean; holdSlides?: boolean }): Promise<string[]> {
  await page.addInitScript({ content: `window.__ae ??= () => {};\nwindow.holdSlides = ${holdSlides};\n${LISTENER}` });
  await page.goto("/a11-1058-slider.html");
  await tabThrough(page, { waitForReading, tabs: 4 });      // one Tab a slide
  return page.evaluate(() => (window as unknown as { ignored: string[] }).ignored);
}

test("a walk that waits for each stop's reading presses no Tab while the slider slides", async ({ page }) => {
  expect(await walkTheSlider(page, { waitForReading: true })).toEqual([]);
});

// The control: the slide is held until the next Tab has been pressed, as it is on a machine where a walk at its own pace is the faster.
test("the same slider ignores a Tab pressed while it slides", async ({ page }) => {
  expect(await walkTheSlider(page, { waitForReading: false, holdSlides: true })).toEqual(["Slide three"]);
});
