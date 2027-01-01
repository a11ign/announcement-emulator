import { execFile } from "node:child_process";
import { writeFileSync } from "node:fs";
import { createServer } from "node:http";
import { createRequire } from "node:module";
import type { AddressInfo } from "node:net";
import { dirname, join } from "node:path";
import process from "node:process";
import { promisify } from "node:util";

import { expect, test, type TestInfo } from "@playwright/test";
import type { JSONReport, JSONReportTestResult } from "@playwright/test/reporter";

import type { Noted, Serving, Walked, WalkNote } from "./a11-228-held-walk.types.ts";

const suite = join(import.meta.dirname, "..", "..");
const playwright = join(dirname(createRequire(import.meta.url).resolve("@playwright/test/package.json")), "cli.js");

/**
 * Two links and a field. A reading of the field is under way for 300 ms of the page's time after it takes the focus, as Foresay's is (`__aeReading`, runtime/page_script.py), and a key pressed before it ends is told of.
 * The first reading of the second link never ends. 900 ms after the last key the page asks for one more file, which it can only do while its time goes on.
 */
const PAGE = `<!doctype html><title>walk</title><a href="#one">One</a> <a href="#two">Two</a> <input aria-label="field">
<script>
  const field = document.querySelector("input");
  let isReading = false, late;
  const two = document.querySelectorAll("a")[1];
  let visits = 0;
  two.addEventListener("focus", () => { visits += 1; });
  window.__aeReading = () => isReading || (visits === 1 && document.activeElement === two);      // the first reading of the second link never ends: the walk goes on after its guard
  field.addEventListener("focus", () => { isReading = true; setTimeout(() => { isReading = false; }, 300); });
  field.addEventListener("keydown", () => { if (isReading) fetch("/early"); });
  field.addEventListener("input", () => { clearTimeout(late); late = setTimeout(() => fetch("/late"), 900); });
</script>`;

test("the corpus walk with the page's clock held is one step, gives the page its time after the typing, and stops where it stops unheld", async ({}, info) => {
  test.info().skip(process.platform !== "linux", "Chromium lets nobody else draw its frames on macOS");
  test.setTimeout(240_000);
  const held = await walk(info, "1");
  const unheld = await walk(info, "");
  expect([held.statuses, unheld.statuses]).toEqual([["passed"], ["passed"]]);
  expect(held.steps).toContain("the walk");
  expect(unheld.steps, "unset, a walk is as it was").not.toContain("the walk");
  expect(held.stops).toEqual(unheld.stops);
  expect(held.asked, "the reading of the field had ended before a key, and the last wait was made").toEqual(["/late"]);
});

/** What the corpus project does with the page, run on its own with `AE_PAGE_CLOCK` as `clock`, into the output folder of `info`. */
async function walk(info: TestInfo, clock: string): Promise<Walked> {
  const { server, address, asked } = await servePage();
  const pages = info.outputPath(`pages-${clock}.json`);
  writeFileSync(pages, JSON.stringify([{ address }]));
  const report = await runCorpusProject(info.outputPath(`walk-${clock}`), pages, clock);
  server.close();
  return walkedIn(report, asked);
}

/** Serves the page, and notes what else is asked of it. */
async function servePage(): Promise<Serving> {
  const asked: string[] = [];
  const server = createServer((request, response) => {
    if (request.url === "/early" || request.url === "/late") asked.push(request.url);
    response.writeHead(200, { "content-type": "text/html" }).end(request.url === "/" ? PAGE : "");
  });
  await new Promise<void>((resolve) => server.listen(0, "127.0.0.1", resolve));
  return { server, asked, address: `http://127.0.0.1:${(server.address() as AddressInfo).port}/` };
}

/** The report of the corpus project over `pages`, into `output`, with `AE_PAGE_CLOCK` as `clock`: an agreement run as the walk sees one, with no Foresay attached. */
async function runCorpusProject(output: string, pages: string, clock: string): Promise<JSONReport> {
  const outer = Object.entries(process.env).filter(([key]) => !key.startsWith("ANNOUNCEMENT_EMULATOR"));
  const environment = { ...Object.fromEntries(outer), AE_PAGE_CLOCK: clock, ANNOUNCEMENT_EMULATOR_REPORT_FOCUS: "1", CORPUS_PAGES: pages, SAMPLE_SUITE_PORT: "", PLAYWRIGHT_JSON_OUTPUT_NAME: undefined, PLAYWRIGHT_JSON_OUTPUT_FILE: undefined };
  const commandLine = [playwright, "test", "--config", "playwright.plain.config.ts", "--project=corpus", "--workers=1", "--reporter=json", `--output=${output}`];
  const running = promisify(execFile)(process.execPath, commandLine, { cwd: suite, env: environment, maxBuffer: 1 << 26 });
  const { stdout } = await running;
  return JSON.parse(stdout) as JSONReport;
}

function walkedIn(report: JSONReport, asked: string[]): Walked {
  const results = report.suites.flatMap((each) => each.specs).flatMap((spec) => spec.tests[0]?.results ?? []);
  const steps = results.flatMap((result) => (result.steps ?? []).map((step) => step.title));
  return { statuses: results.map((result) => String(result.status)), steps, stops: results.map(stopsOf), asked };
}

function stopsOf({ attachments }: JSONReportTestResult): unknown {
  const noted: Noted | undefined = attachments.find((each) => each.name === "test-walk.json");
  return noted?.body ? (JSON.parse(Buffer.from(noted.body, "base64").toString()) as WalkNote).stops : "not attached";
}
