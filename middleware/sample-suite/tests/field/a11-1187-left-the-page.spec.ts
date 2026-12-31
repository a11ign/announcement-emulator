import { execFileSync } from "node:child_process";
import { writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { dirname, join } from "node:path";
import { test, expect } from "@playwright/test";
import type { JSONReport } from "@playwright/test/reporter";

// The corpus walk loads a page again before it types where a Tab left the page, as the box does (A11-1187). The corpus project itself is run on a page its Tabs leave, on one that keeps the focus, and on one they leave only after the fleet's cap.
const suite = join(import.meta.dirname, "..", "..");
const playwright = join(dirname(createRequire(import.meta.url).resolve("@playwright/test/package.json")), "cli.js");
const LOADED_AGAIN = "a Tab left the page, which is loaded again before Escape and typing";

// eslint-disable-next-line no-empty-pattern -- Playwright reads the first parameter as the fixtures asked for: none, since the walk is a run of its own
test("the corpus walk loads again the page its Tabs left, and no other", async ({}, info) => {
  test.skip(process.platform !== "linux", "a Linux reading's, as the other second load is");
  test.setTimeout(420_000);      // three walks, each to its cap at the pace of a Tab every 300 ms
  const pages = info.outputPath("pages.json");
  writeFileSync(pages, JSON.stringify([{ address: "/a11-1187/menu-copy.html" }, { address: "/a11-1187/trap.html" }, { address: "/a11-1187/past-the-cap.html" }]));
  // a run of its own: a server on a port of its own (base.config.ts), and its results kept out of this run's
  const report = execFileSync(process.execPath, [playwright, "test", "--config", "playwright.plain.config.ts", "--project=corpus", "--reporter=json", "--output", info.outputPath("corpus")],
    { cwd: suite, env: { ...process.env, CORPUS_PAGES: pages, SAMPLE_SUITE_PORT: "" }, encoding: "utf8", maxBuffer: 32 * 1024 * 1024 });
  const specs = (JSON.parse(report) as JSONReport).suites.flatMap((s) => s.specs);
  const said = Object.fromEntries(specs.map((spec) => [spec.title, spec.tests.flatMap((t) => t.results).flatMap((r) => r.stderr).map((e) => ("text" in e ? e.text : "")).join("")]));
  expect(said["keyboard walk of /a11-1187/menu-copy.html"]).toContain(LOADED_AGAIN);
  expect(said["keyboard walk of /a11-1187/trap.html"]).not.toContain(LOADED_AGAIN);
  expect(said["keyboard walk of /a11-1187/past-the-cap.html"]).not.toContain(LOADED_AGAIN);
});
