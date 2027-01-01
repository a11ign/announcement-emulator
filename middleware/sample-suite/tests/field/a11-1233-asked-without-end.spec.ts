import process from "node:process";

import { expect, test } from "@playwright/test";

import { gotoHeld } from "../corpus/clock/page-clock.ts";
import { from, html, onDrawnPage, script } from "./a11-228-served.ts";
import type { AskingPage, Printing } from "./a11-1233-asked-without-end.types.ts";

/**
 * A held page that asks for one file again as soon as it has it (18540) has its second answer of a step held until the next one (tests/corpus/clock/page-files.ts). Loaded again then, the new document
 * waited behind that answer, and the browser answered nothing of the step until the document was there (A11-1233): the load ended only as not done.
 */

/** The page asks for `file` without end; its frame's document is asked for while it does. */
const PAGES = from({
  "": html(`<script>window.answered = 0; (function ask() { fetch("file").then((got) => got.text()).then(() => { window.answered += 1; ask(); }); })();</script>`),
  file: script("1"),
});

/** a guard of a step short enough to meet here: what ended such a load before was a guard, which says so in the run's output */
const BOUNDS = { stepGuardMs: 10_000 };

test.beforeEach(() => { test.info().skip(process.platform === "darwin", "Chromium lets nobody else draw its frames on macOS"); });

test("a page that asks for one file without end is loaded a second time", async ({ playwright }) => {
  await onDrawnPage({ playwright, route: PAGES }, async ({ page, url }) => {
    const printed = await printedBy(async () => {
      await gotoHeld(page, url, BOUNDS);
      await page.waitForTimeout(500);
      await gotoHeld(page, url);
      await page.waitForTimeout(500);
    });
    const answered = await page.evaluate(() => (globalThis as unknown as AskingPage).answered);
    expect(printed, "no step met its guard").toEqual([]);
    expect(answered, "the second load's script is still answered").toBeGreaterThan(0);
  });
});

/** What `work` printed with `console.log`. */
async function printedBy(work: Printing): Promise<string[]> {
  const printed: string[] = [];
  const { log } = console;
  console.log = (line: string) => { printed.push(line); };
  const [outcome] = await Promise.allSettled([work()]);
  console.log = log;
  expect(outcome.status).toBe("fulfilled");
  return printed;
}
