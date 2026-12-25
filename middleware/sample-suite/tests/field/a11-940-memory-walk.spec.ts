import { execFile } from "node:child_process";
import { writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { dirname, join } from "node:path";
import process from "node:process";
import { promisify } from "node:util";
import { test, expect } from "@playwright/test";
import type { JSONReport, JSONReportTestResult } from "@playwright/test/reporter";

// The corpus walk fails a page whose tab passes the limit, that page alone (A11-940, ../corpus/memory.ts). The corpus project itself is run on two local pages, under a low limit: the first keeps allocating.
const suite = join(import.meta.dirname, "..", "..");
const playwright = join(dirname(createRequire(import.meta.url).resolve("@playwright/test/package.json")), "cli.js");

/** The last result of each page's walk, in the pages' order, whether the run passed or not. */
async function walked(pages: string, output: string): Promise<JSONReportTestResult[]> {
  // a run of its own: a server on a port of its own (base.config.ts), one worker so that the second page is walked after the first, and its results kept out of this run's
  const env = { ...process.env, CORPUS_PAGES: pages, CORPUS_TAB_LIMIT_MB: "400", SAMPLE_SUITE_PORT: "", PLAYWRIGHT_JSON_OUTPUT_NAME: undefined, PLAYWRIGHT_JSON_OUTPUT_FILE: undefined };
  const args = [playwright, "test", "--config", "playwright.plain.config.ts", "--project=corpus", "--workers=1", "--reporter=json", `--output=${output}`];
  const { stdout } = await promisify(execFile)(process.execPath, args, { cwd: suite, env, maxBuffer: 1 << 26 }).catch((error: { stdout: string }) => error);
  return (JSON.parse(stdout) as JSONReport).suites.flatMap((s) => s.specs.flatMap((spec) => spec.tests.map((t) => t.results.at(-1)!)));
}

// eslint-disable-next-line no-empty-pattern -- Playwright reads the first parameter as the fixtures asked for: none, since the walk is a run of its own
test("in the corpus walk, a tab over the limit fails its own test, and the next one passes", async ({}, info) => {
  test.skip(process.platform !== "linux", "memory is read from /proc");
  test.setTimeout(240_000);      // the second page is walked in full
  const pages = info.outputPath("pages.json");
  writeFileSync(pages, JSON.stringify([{ address: "/a11-940/grows.html" }, { address: "/a11-940/still.html" }]));
  const [grows, still] = await walked(pages, info.outputPath("corpus"));
  expect(grows!.status).toBe("failed");
  expect(grows!.errors.map((e) => e.message).join("\n")).toMatch(/the tab of \/a11-940\/grows\.html held \d+ MB, over the limit of 400 MB/);
  expect(still!.status).toBe("passed");
  const attached = still!.attachments.find((a) => a.name === "test-memory.json")!;
  const report = JSON.parse(Buffer.from(attached.body!, "base64").toString()) as { tabWalk: { start: unknown; end: unknown }; overLimit?: unknown };
  expect(report.tabWalk.start).not.toBeNull();      // the walk says when its Tabs run
  expect(report.overLimit).toBeUndefined();
});
