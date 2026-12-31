import { mkdirSync, mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import process from "node:process";

import { expect, type Page, test } from "@playwright/test";

import { readSample, watchMemory } from "../corpus/memory.ts";
import type { Watch } from "../corpus/memory.types.ts";
import type { Peak, WatchedDuring } from "./a11-940-memory.types.ts";

// What the corpus walk reads of each page's memory, and the limit on a tab (A11-940, ../corpus/memory.ts).

async function watched(page: Page, options: Partial<Watch>, during: WatchedDuring): Promise<Record<string, unknown>> {
  const watch = await watchMemory({ browser: page.context().browser()!, context: page.context(), info: test.info(), address: "a page", ...options });
  await during();
  await watch.finish();
  return JSON.parse(test.info().attachments.findLast((a) => a.name === "test-memory.json")!.body!.toString()) as Record<string, unknown>;
}

test("a reading sums the browser and the copy, and takes the largest renderer", () => {
  const MB = 1024;
  // the runner 10 holds the worker 11, which holds the browser 12 with two renderers, and a runtime 15; 99 is another's
  const root = fakeProc([
    [10, 1, "node", 100 * MB, 0, 0], [11, 10, "node", 50 * MB, 0, 0], [12, 11, "headless (shell)", 200 * MB, 0, 0],
    [13, 12, "headless (shell)", 300 * MB, 40 * MB, 350 * MB], [14, 12, "headless (shell)", 20 * MB, 0, 500 * MB], [15, 10, "python3", 80 * MB, 0, 0], [99, 1, "node", 4000 * MB, 0, 0],
  ]);
  const ofBrowser = [{ id: 12, type: "browser" }, { id: 13, type: "renderer" }, { id: 14, type: "renderer" }, { id: 77, type: "renderer" }];      // 77 has ended
  expect(readSample(root, 10, ofBrowser)).toEqual({ renderer: 340, rendererRss: 500, browser: 560, copy: 790, renderers: [{ pid: 13, mb: 350 }, { pid: 14, mb: 500 }, { pid: 77, mb: 0 }], copyProcesses: { node: 2, "headless (shell)": 3, python3: 1 } });
});

test("a page that does not grow has its peaks attached and is not closed", async ({ page }) => {
  test.skip(process.platform !== "linux", "memory is read from /proc");
  const report = await watched(page, { everyMs: 100 }, async () => { await page.goto("/a11-940/still.html"); await page.waitForTimeout(500); });
  const peak = report.peak as Record<"renderer" | "browser" | "copy", Peak>;
  expect(report.samples).toBeGreaterThan(1);
  expect(report.failedSamples).toBe(0);
  expect(peak.renderer.mb).toBeGreaterThan(0);
  expect(peak.browser.mb).toBeGreaterThanOrEqual(peak.renderer.mb);
  expect(peak.copy.mb).toBeGreaterThan(peak.browser.mb);      // the runner and the worker are in the copy too
  expect(report.overLimit).toBeUndefined();
  expect(page.isClosed()).toBe(false);
});

for (const growing of ["grows.html", "busy.html"]) test(`a tab over the limit is closed, and it alone (${growing})`, async ({ context, page }) => {
  test.skip(process.platform !== "linux", "memory is read from /proc");
  const beside = await context.newPage();
  await beside.goto("/a11-940/still.html");
  const watch = await watchMemory({ browser: page.context().browser()!, context, info: test.info(), address: "a page", limitMb: 400, everyMs: 100 });
  await page.goto(`/a11-940/${growing}`);
  await expect.poll(() => page.isClosed(), { timeout: 20_000 }).toBe(true);
  await expect(watch.finish()).rejects.toThrow(/over the limit of 400 MB/);
  expect(beside.isClosed()).toBe(false);
  await expect(beside.locator("h1")).toHaveText("A page that does not grow");
});

test("a tab already over the limit is closed at the first reading", async ({ page }) => {
  test.skip(process.platform !== "linux", "memory is read from /proc");
  const watch = await watchMemory({ browser: page.context().browser()!, context: page.context(), info: test.info(), address: "a page", limitMb: 1, everyMs: 50 });
  await expect.poll(() => page.isClosed()).toBe(true);
  await new Promise((done) => setTimeout(done, 300));
  await expect(watch.finish()).rejects.toThrow(/^the tab of a page held \d+ MB, over the limit of 1 MB$/);
});

/** A watch under the walk's own limit (no `limitMb`): the browser and its renderers are real, and each renderer holds `heldMb` by the /proc it is read from. */
async function watchedUnderTheWalksLimit(page: Page, heldMb: number) {
  await page.goto("/a11-940/still.html");
  const browser = page.context().browser()!;
  const { processInfo } = await (await browser.newBrowserCDPSession()).send("SystemInfo.getProcessInfo");
  const root = fakeProc(processInfo.filter((p) => p.type === "renderer").map(({ id }) => [id, 1, "renderer", heldMb * 1024, 0, 0]));
  return watchMemory({ browser, context: page.context(), info: test.info(), address: "a page", root, everyMs: 100 });
}

/** A /proc of its own: `[pid, ppid, name, PssKb, SwapPssKb, VmRssKb]` for each process. */
function fakeProc(processes: [number, number, string, number, number, number][]): string {
  const root = mkdtempSync(join(tmpdir(), "proc-"));
  for (const [pid, ppid, name, pss, swap, rss] of processes) {
    mkdirSync(join(root, String(pid)));
    writeFileSync(join(root, String(pid), "stat"), `${pid} (${name}) S ${ppid} 1 1 0\n`);
    writeFileSync(join(root, String(pid), "smaps_rollup"), `Rss: 9999999 kB\nPss: ${pss} kB\nSwapPss: ${swap} kB\n`);
    writeFileSync(join(root, String(pid), "status"), `Name:\t${name}\nVmRSS:\t${rss} kB\n`);
  }
  return root;
}

test("a tab that holds 1200 MB is left open under the walk's own limit", async ({ page }) => {
  test.skip(process.platform !== "linux", "memory is read from /proc");
  const watch = await watchedUnderTheWalksLimit(page, 1200);
  await watch.finish();      // it takes a last reading, so the limit has been held against this size
  expect(page.isClosed()).toBe(false);
});

test("a tab that holds 1201 MB is closed under the walk's own limit", async ({ page }) => {
  test.skip(process.platform !== "linux", "memory is read from /proc");
  const watch = await watchedUnderTheWalksLimit(page, 1201);
  await expect.poll(() => page.isClosed()).toBe(true);
  await expect(watch.finish()).rejects.toThrow("the tab of a page held 1201 MB, over the limit of 1200 MB");
});

test("a host with no /proc says so, and the walk goes on", async ({ page }) => {
  const report = await watched(page, { root: join(tmpdir(), "no-such-proc") }, () => page.goto("/a11-940/still.html"));
  expect(report.unavailable).toContain("ENOENT");
  await expect(page.locator("h1")).toHaveText("A page that does not grow");
});
