import { mkdirSync, mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import process from "node:process";
import { test, expect, type Page } from "@playwright/test";
import { readSample, watchMemory, type Watch } from "../corpus/memory.ts";
import { runCheckConfig } from "./child-run.ts";

// What the corpus walk reads of each page's memory, and the limit on a tab (A11-940, ../corpus/memory.ts).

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

async function watched(page: Page, options: Partial<Watch>, during: () => Promise<unknown>): Promise<Record<string, unknown>> {
  const watch = await watchMemory({ browser: page.context().browser()!, context: page.context(), info: test.info(), address: "a page", ...options });
  await during();
  await watch.finish();
  return JSON.parse(test.info().attachments.filter((a) => a.name === "test-memory.json").at(-1)!.body!.toString()) as Record<string, unknown>;
}

/** What the child run printed, whether it passed or failed. */
function whatItPrinted(config: string): string {
  try { return runCheckConfig(config); } catch (error) { return (error as Error).message; }
}

test("a reading sums the browser and the copy, and takes the largest renderer", () => {
  const MB = 1024;
  // the runner 10 holds the worker 11, which holds the browser 12 with two renderers, and a runtime 15; 99 is another's
  const root = fakeProc([
    [10, 1, "node", 100 * MB, 0, 0], [11, 10, "node", 50 * MB, 0, 0], [12, 11, "headless (shell)", 200 * MB, 0, 0],
    [13, 12, "headless (shell)", 300 * MB, 40 * MB, 350 * MB], [14, 12, "headless (shell)", 20 * MB, 0, 500 * MB], [15, 10, "python3", 80 * MB, 0, 0], [99, 1, "node", 4000 * MB, 0, 0],
  ]);
  const ofBrowser = [{ id: 12, type: "browser" }, { id: 13, type: "renderer" }, { id: 14, type: "renderer" }, { id: 77, type: "renderer" }];      // 77 has ended
  expect(readSample(root, 10, ofBrowser)).toEqual({ renderer: 340, rendererRss: 500, browser: 560, copy: 790, copyProcesses: { node: 2, "headless (shell)": 3, python3: 1 } });
});

test("a page that does not grow has its peaks attached and is not closed", async ({ page }) => {
  test.skip(process.platform !== "linux", "memory is read from /proc");
  const report = await watched(page, { everyMs: 100 }, async () => { await page.goto("/a11-940/still.html"); await page.waitForTimeout(500); });
  const peak = report.peak as Record<"renderer" | "browser" | "copy", { mb: number; phase: string }>;
  expect(report.samples).toBeGreaterThan(1);
  expect(report.failedSamples).toBe(0);
  expect(peak.renderer.mb).toBeGreaterThan(0);
  expect(peak.browser.mb).toBeGreaterThanOrEqual(peak.renderer.mb);
  expect(peak.copy.mb).toBeGreaterThan(peak.browser.mb);      // the runner and the worker are in the copy too
  expect(report.overLimit).toBeUndefined();
  expect(page.isClosed()).toBe(false);
});

test("a host with no /proc says so, and the walk goes on", async ({ page }) => {
  const report = await watched(page, { root: join(tmpdir(), "no-such-proc") }, () => page.goto("/a11-940/still.html"));
  expect(report.unavailable).toContain("ENOENT");
  await expect(page.locator("h1")).toHaveText("A page that does not grow");
});

test("in the corpus walk, a tab over the limit fails its own test, and the next one passes", () => {
  test.skip(process.platform !== "linux", "memory is read from /proc");
  test.setTimeout(240_000);      // the second page is walked in full
  const printed = whatItPrinted("memory.check.config.ts");
  expect(printed).toMatch(/the tab of file:\S+\/a11-940\/grows\.html held \d+ MB, over the limit of 400 MB/);
  expect(printed).toContain("1 failed");
  expect(printed).toContain("1 passed");
});
