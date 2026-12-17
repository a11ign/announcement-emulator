import type { PlaywrightTestConfig } from "@playwright/test";
import { STATE } from "./tests/banner/state.ts";

// The suite's configuration as a team has it. Nothing here mentions a screen reader.
export const config: PlaywrightTestConfig = {
  testDir: "./tests",
  fullyParallel: true,
  workers: process.env.WORKERS ? Number(process.env.WORKERS) : 2,
  reporter: [["html", { open: "never" }], ["json", { outputFile: "test-results/report.json" }]],
  webServer: { command: "node serve.mjs", url: "http://127.0.0.1:4173/index.html", reuseExistingServer: true },
  use: { baseURL: "http://127.0.0.1:4173" },
  projects: [
    { name: "fixtures", testDir: "./tests/fixtures" },
    // contexts the suite opens itself (`browser.newContext()`): the DevTools tree serves them like any other page (A11-229)
    { name: "contexts", testDir: "./tests/contexts" },
    // pages written for the faults the agreement measurement attributed to the middleware (A11-234): one test for each, recorded and replayed in middleware/runtime
    { name: "misses", testDir: "./tests/misses" },
    // the window the fleet's Edge reports (innerWidth x innerHeight), so that what is on the screen when a stop is read is what was on its screen (A11-644): a page is set to the size its fleet records say (corpus.spec.ts),
    // and a page whose records say none is read at Foresay's default, which is the fleet's own, 1920 x 1009. No size is fixed here: it was 1008 x 729, which 22 of the first set's records were not.
    { name: "corpus", testDir: "./tests/corpus", timeout: 180_000 },
    // the corpus walk with each page's consent banner dismissed first, as a team's own suite would (A11-583): the setup dismisses and keeps the browser's memory of it, the walk loads the page with it
    { name: "banner-setup", testDir: "./tests/banner", testMatch: "dismiss.setup.ts", timeout: 180_000 },
    { name: "banner", testDir: "./tests/banner", testMatch: "banner-held.spec.ts", dependencies: ["banner-setup"], timeout: 180_000, use: { viewport: { width: 1008, height: 729 }, storageState: STATE } },
    // the same walk on table- and list-heavy pages (A11-229, step 2: results/tree-source-structure/rule.md)
    { name: "structure", testDir: "./tests/structure", timeout: 180_000, use: { viewport: { width: 1008, height: 729 } } },
    // the structure project's pages at the pace of a test that waits for the page: the cost of reading the tree is measured with it (A11-229, step 2: results/devtools-source/cost)
    { name: "paced", testDir: "./tests/paced", timeout: 300_000, use: { viewport: { width: 1008, height: 729 } } },
    // the five pages the structure measurement left out for their size, 705 to 1,770 tab stops (A11-229, step 2): the middleware predicted nothing for them
    { name: "large", testDir: "./tests/large", timeout: 900_000, use: { viewport: { width: 1008, height: 729 } } },
    // two small local pages that carry the fields the DevTools tree source was found to lack; their recordings are the fixtures it is held to (A11-229, step 1)
    { name: "fields", testDir: "./tests/fields" },
    // how the walk's test reaches the first text field where a click cannot (A11-647): a local page, run with no middleware
    { name: "field", testDir: "./tests/field", timeout: 60_000, use: { viewport: { width: 1008, height: 729 } } },
    // four tests on a local page of 6000 rows, whose tree takes seconds to read (A11-598): run by hand with one worker, not in CI
    { name: "heavy", testDir: "./tests/heavy", timeout: 180_000 },
  ],
};
