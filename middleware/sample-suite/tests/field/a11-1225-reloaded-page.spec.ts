import { spawn } from "node:child_process";
import type { RequestListener } from "node:http";
import process from "node:process";
import { setTimeout as sleep } from "node:timers/promises";

import { expect, type Page, test } from "@playwright/test";

import { drawnPage } from "../corpus/clock/drawn-page.ts";
import { gotoHeld } from "../corpus/clock/page-clock.ts";
import type { Held } from "./a11-228-page-clock.types.ts";
import { from, html, onDrawnPage, script } from "./a11-228-served.ts";
import type { NotingPage, Printing, Times, Work } from "./a11-1225-reloaded-page.types.ts";

/** A held page's own time starts at 0 in every load of it (A11-1225, tests/corpus/clock/page-clock.ts): it started as far on as the held time was ahead of the computer's clock, another number in every reading. */

const NOTE = "performance.now()";
const PAGES = from({
  "": html(`<script>window.times = { first: ${NOTE} }</script><script src=file.js></script><iframe src=frame></iframe>
<script>addEventListener("load", () => { times.load = ${NOTE}; }); setTimeout(() => { times.timer = ${NOTE}; }, 220);</script>`),
  "file.js": script(`times.file = ${NOTE}`),
  frame: html(`<script>parent.times.frame = ${NOTE}</script>`),
});

/** `route`, with another delay for each request, up to 120 ms. */
const late = (route: RequestListener): RequestListener => {
  let requests = 0;
  return (request, response) => { setTimeout(() => route(request, response), (++requests * 37) % 121); };
};

const LOADS = 10;
const AT_THE_START = { first: 0, file: expect.any(Number), frame: expect.any(Number), load: expect.any(Number), timer: expect.any(Number) };

test.beforeEach(() => { test.info().skip(process.platform === "darwin", "Chromium lets nobody else draw its frames on macOS"); });

for (const processes of [0, 2]) {
  test(`ten loads of a held page give the same times of its own, beside ${processes} busy processes`, async ({ playwright }) => {
    await besideBusy(processes, () => onDrawnPage({ playwright, route: late(PAGES) }, async (held) => {
      const loads = await timesOfLoads(held);
      expect(loads[0]).toEqual(AT_THE_START);
      expect(loads).toEqual(Array.from({ length: LOADS }, () => loads[0]));
    }));
  });
}

/** What each of LOADS loads of one `page`, at `url`, noted. The walk waits a different time after each, so that the held time is ahead by a different amount at the next. */
async function timesOfLoads({ page, url }: Held): Promise<Times[]> {
  const loads: Times[] = [];
  while (loads.length < LOADS) loads.push(await timesOfOneLoad({ page, url }, 300 + loads.length * 100));
  return loads;
}

async function timesOfOneLoad({ page, url }: Pick<Held, "page" | "url">, waitMs: number): Promise<Times> {
  await gotoHeld(page, url);
  await page.waitForTimeout(waitMs);
  return timesOf(page);
}

/** What `page` noted, in whole ms: Chromium rounds to 0.1 ms, and 9.9 and 10.1 were seen for 10. */
async function timesOf(page: Page): Promise<Times> {
  const noted = await page.evaluate(() => (globalThis as unknown as NotingPage).times);
  return Object.fromEntries(Object.entries(noted).map(([at, ms]) => [at, Math.round(ms)]));
}

/** Runs `work` while `processes` others only use the processor. */
async function besideBusy(processes: number, work: Work): Promise<void> {
  const busy = Array.from({ length: processes }, () => spawn(process.execPath, ["-e", "for (;;);"], { stdio: "ignore" }));
  try {
    await work();
  } finally {
    for (const one of busy) one.kill("SIGKILL");
  }
}

test("a held page loaded after the computer's clock has passed the held time starts at 0", async ({ playwright }) => {
  await onDrawnPage({ playwright, route: PAGES }, async ({ page, url }) => {
    await gotoHeld(page, url);
    await page.waitForTimeout(500);
    await sleep(1500);
    await gotoHeld(page, url);
    const { first } = await timesOf(page);
    expect(first).toBe(0);
  });
});

test("a held page loaded again after about:blank, and a new page of the context, start at 0", async ({ playwright }) => {
  await onDrawnPage({ playwright, route: PAGES }, async ({ context, page, url }) => {
    await gotoHeld(page, url);
    await page.waitForTimeout(2000);
    await gotoHeld(page, "about:blank");
    await gotoHeld(page, url);
    const again = await timesOf(page);
    expect(again.first, "after about:blank").toBe(0);
    await page.waitForTimeout(2000);
    const other = await drawnPage(context);
    await gotoHeld(other, url);
    const inNew = await timesOf(other);
    expect(inNew.first, "in a new page").toBe(0);
  });
});

test("a load that waits long for the computer's clock says in the run's output how long, and one that does not says nothing", async ({ playwright }) => {
  await onDrawnPage({ playwright, route: PAGES }, async ({ page, url }) => {
    const atOnce = await printedBy(() => gotoHeld(page, url));
    await page.waitForTimeout(5000);
    const afterWaiting = await printedBy(() => gotoHeld(page, url));
    expect(atOnce).toEqual([]);
    expect(afterWaiting).toEqual([expect.stringMatching(/^page-clock: the load of http:\S+ waits \d{4,} ms for the computer's clock$/)]);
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
