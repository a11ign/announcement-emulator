import { execFileSync } from "node:child_process";
import { writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { dirname, join } from "node:path";
import { test, expect } from "@playwright/test";
import type { JSONReport } from "@playwright/test/reporter";

// The corpus walk's quiet is made with the page at its end (A11-972). The corpus project itself is run on one local page, whose first Tab stop says "after the end" only if it had rested there for the quiet.
const suite = join(import.meta.dirname, "..", "..");
const playwright = join(dirname(createRequire(import.meta.url).resolve("@playwright/test/package.json")), "cli.js");

// eslint-disable-next-line no-empty-pattern -- Playwright reads the first parameter as the fixtures asked for: none, since the walk is a run of its own
test("the corpus walk has left a page at its end through its quiet, and its first Tab goes to the first control", async ({}, info) => {
  test.setTimeout(180_000);      // the walk goes on to its cap, at the pace of a Tab every 300 ms
  const pages = info.outputPath("pages.json");
  writeFileSync(pages, JSON.stringify([{ address: "/a11-972/page-end.html" }]));
  // a run of its own: a server on a port of its own (base.config.ts), and its results kept out of this run's
  const report = execFileSync(process.execPath, [playwright, "test", "--config", "playwright.plain.config.ts", "--project=corpus", "--reporter=json", "--output", info.outputPath("corpus")],
    { cwd: suite, env: { ...process.env, CORPUS_PAGES: pages, SAMPLE_SUITE_PORT: "" }, encoding: "utf8", maxBuffer: 32 * 1024 * 1024 });
  const results = (JSON.parse(report) as JSONReport).suites.flatMap((s) => s.specs.flatMap((spec) => spec.tests.flatMap((t) => t.results)));
  const walk = results.flatMap((r) => r.attachments).find((a) => a.name === "test-walk.json");
  expect(JSON.parse(Buffer.from(walk!.body!, "base64").toString()).stops[0]).toBe("BUTTON#first:Start after the end");
});
