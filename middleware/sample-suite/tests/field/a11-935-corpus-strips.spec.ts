import { execFileSync } from "node:child_process";
import { writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { dirname, join } from "node:path";
import { test, expect } from "@playwright/test";
import type { JSONReport } from "@playwright/test/reporter";

// The corpus walk reads the strips through before its first Tab (A11-935). The corpus project itself is run on one local page, whose first Tab stop says "Play carousel" only once its strip was scrolled.
const suite = join(import.meta.dirname, "..", "..");
const playwright = join(dirname(createRequire(import.meta.url).resolve("@playwright/test/package.json")), "cli.js");

// eslint-disable-next-line no-empty-pattern -- Playwright reads the first parameter as the fixtures asked for: none, since the walk is a run of its own
test("the corpus walk has moved a page's strip on by its first Tab", async ({}, info) => {
  test.setTimeout(180_000);      // the walk goes on to its cap, at the pace of a Tab every 300 ms
  const pages = info.outputPath("pages.json");
  writeFileSync(pages, JSON.stringify([{ address: "/a11-972/strips-turning.html" }]));
  // a run of its own: a server on a port of its own (base.config.ts), and its results kept out of this run's
  const report = execFileSync(process.execPath, [playwright, "test", "--config", "playwright.plain.config.ts", "--project=corpus", "--reporter=json", "--output", info.outputPath("corpus")],
    { cwd: suite, env: { ...process.env, CORPUS_PAGES: pages, SAMPLE_SUITE_PORT: "" }, encoding: "utf8", maxBuffer: 32 * 1024 * 1024 });
  const results = (JSON.parse(report) as JSONReport).suites.flatMap((s) => s.specs.flatMap((spec) => spec.tests.flatMap((t) => t.results)));
  const walk = results.flatMap((r) => r.attachments).find((a) => a.name === "test-walk.json");
  expect(JSON.parse(Buffer.from(walk!.body!, "base64").toString()).stops[0]).toBe("BUTTON#state:Play carousel");
});
