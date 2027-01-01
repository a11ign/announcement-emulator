/**
 * One form of one case (A11-1202): `BENCH_FORM` is `control` (Playwright alone), `sweeps` or `nosweeps`, and `BENCH_PACKAGE` the built Foresay of the side under measure.
 */
import { defineConfig } from "@playwright/test";

import { BROWSER_CASES } from "./cases.mjs";

const form = process.env.BENCH_FORM;
const made = BROWSER_CASES[process.env.BENCH_CASE];
const origin = `http://127.0.0.1:${process.env.BENCH_PORT}`;

/** The window is the one Foresay gives a project that says none, given here so that the control's is the same. */
const config = {
  testDir: ".",
  testMatch: "scenarios.spec.mjs",
  fullyParallel: true,
  workers: made.workers,
  timeout: made.timeoutMs ?? 120_000,
  outputDir: "../test-results/output",
  reporter: [["./timing-reporter.mjs", { out: process.env.BENCH_REPORT }]],
  webServer: { command: "node serve.mjs", url: `${origin}/ready`, env: { PORT: process.env.BENCH_PORT }, reuseExistingServer: false },
  use: { baseURL: origin, viewport: { width: 1920, height: 1009 } },
};

/** The config with the side's Foresay attached to it. */
async function attached() {
  const { withAnnouncements } = await import(process.env.BENCH_PACKAGE);
  return withAnnouncements(config, { sweeps: form === "sweeps" });
}

export default defineConfig(form === "control" ? config : await attached());
