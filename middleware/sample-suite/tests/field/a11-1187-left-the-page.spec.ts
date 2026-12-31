import { execFileSync } from "node:child_process";
import { writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { dirname, join } from "node:path";
import process from "node:process";

import { expect, test } from "@playwright/test";
import type { JSONReport } from "@playwright/test/reporter";

/**
 * The corpus walk loads a page again before it types where a Tab left the page, as the box does (A11-1187). The corpus project itself is run on a page its Tabs leave, on one that keeps the focus, and on one they leave only after
 * the fleet's cap. The run has a server on a port of its own (base.config.ts), and its results are kept out of this run's.
 */
const suite = join(import.meta.dirname, "..", "..");
const playwright = join(dirname(createRequire(import.meta.url).resolve("@playwright/test/package.json")), "cli.js");
const LOADED_AGAIN = "a Tab left the page, which is loaded again before Escape and typing";
const PAGES = ["menu-copy", "trap", "past-the-cap"].map((name) => ({ address: `/a11-1187/${name}.html` }));
/** Three walks, each to its cap at the pace of a Tab every 300 ms. */
const THREE_WALKS_MS = 420_000;

test("the corpus walk loads again the page its Tabs left, and no other", async ({}, info) => {
  test.setTimeout(THREE_WALKS_MS);
  const pages = info.outputPath("pages.json");
  writeFileSync(pages, JSON.stringify(PAGES));
  const commandLine = [playwright, "test", "--config", "playwright.plain.config.ts", "--project=corpus", "--reporter=json", "--output", info.outputPath("corpus")];
  const report = execFileSync(process.execPath, commandLine, { cwd: suite, env: { ...process.env, CORPUS_PAGES: pages, SAMPLE_SUITE_PORT: "" }, encoding: "utf8", maxBuffer: 1 << 25 });
  const specs = (JSON.parse(report) as JSONReport).suites.flatMap((file) => file.specs);
  const said = new Map(specs.map((spec) => [spec.title, JSON.stringify(spec.tests.flatMap((run) => run.results).flatMap((result) => result.stderr))]));
  const isLoadedAgain = (name: string) => said.get(`keyboard walk of /a11-1187/${name}.html`)?.includes(LOADED_AGAIN) === true;
  expect(isLoadedAgain("menu-copy"), "a page the Tabs left, in a Linux reading").toBe(process.platform === "linux");
  expect(isLoadedAgain("trap"), "a page that keeps the focus").toBe(false);
  expect(isLoadedAgain("past-the-cap"), "a page left only after the fleet's cap").toBe(false);
});
