import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";

import type { PlaywrightTestConfig } from "@playwright/test";

import { STATE } from "./tests/banner/state.ts";
import { withOneBlinkSettings } from "./tests/corpus/clock/blink-settings.ts";
import { DRAWN_BY_THE_WALK, isPageClockHeld } from "./tests/corpus/clock/page-clock.ts";

// Each run serves its pages on a port of its own (A11-654): SAMPLE_SUITE_PORT where a person pins one, else a free loopback port that `tests/free-port.mjs` finds. The runner writes it to the environment while it loads this file,
// and its workers inherit that environment, so every load of the file agrees. The port is found in a child process, because a config cannot await, and not through ../src/ports.ts, because the suite runs from copies with no ../src.
process.env.SAMPLE_SUITE_PORT ||= execFileSync(process.execPath, [fileURLToPath(new URL("tests/free-port.mjs", import.meta.url))], { encoding: "utf8" }).trim();
const port = process.env.SAMPLE_SUITE_PORT;
const origin = `http://127.0.0.1:${port}`;

/**
 * A box's Edge shows its scrollbars, which headless Chromium hides: a page is laid out 15 px narrower there than its `innerWidth` (18135, A11-971).
 * A corpus reading (CORPUS_PAGES set) also runs its browser with the boxes' fonts (tests/corpus/box-fonts.mjs), and stops where they cannot be had. Fetched once, in a child process, as the port is found.
 * A box has no mouse, and its Edge answers `none` to `hover`, `any-hover`, `pointer` and `any-pointer`, where headless Chromium answers `hover` and `fine` (18516: its desktop menu is under `(hover: hover)`, A11-1009).
 * Read on a11y-worker-14, Edge 156.0.4314.42, Windows 26300.9711, 2026-12-26, fleet job fj-20261226T180906Z-33a53f, of pages/a11-1009/media-values.html. The values of the setting: hover none = 1; pointer none = 1.
 */
const NO_MOUSE = "--blink-settings=primaryHoverType=1,availableHoverTypes=1,primaryPointerType=1,availablePointerTypes=1";
/**
 * All of it is a Linux reading's: a macOS one, which has Arial, is read as it was.
 * A box's Edge places letters at fractions of a pixel, and a Linux browser's hinting rounds each letter's width to a whole one: a 14 px fixed-width web font is 8.4 px a letter there and 8 hinted, so a line broke later here (18149, A11-1283).
 */
export function boxesLaunch(commandLine: string[]) {
  if (process.platform !== "linux") return { args: commandLine };
  const boxes = { args: withOneBlinkSettings([...commandLine, NO_MOUSE]), ignoreDefaultArgs: ["--hide-scrollbars"] };
  if (!process.env.CORPUS_PAGES) return boxes;
  process.env.BOX_FONTS_CONFIG ||= execFileSync(process.execPath, [fileURLToPath(new URL("tests/corpus/box-fonts.mjs", import.meta.url))], { encoding: "utf8" }).trim();
  return { ...boxes, args: [...boxes.args, "--font-render-hinting=none"], env: { ...(process.env as Record<string, string>), FONTCONFIG_FILE: process.env.BOX_FONTS_CONFIG } };
}

/**
 * A box's Edge is `en-GB`, where Playwright's own default is `en-US`. 18659: its help widget asks for the words of the browser's language, the saved page holds the `en-GB` file alone, and without it the widget's frame is never drawn
 * (A11-1009). Read on a11y-worker-14, 2026-12-26, fleet job fj-20261226T182741Z-3b4cef, of pages/a11-1009/language.html. A Linux reading's, as the above are.
 */
const BOXES_LANGUAGE = process.platform === "linux" ? { locale: "en-GB" } : {};

/** What a box's Edge is to a page, for the corpus project, which is read beside the fleet's records (A11-934). A team's own tests keep their browser's. */
const BOXES_EDGE = {
  /** The boxes run Edge, and a page reads it in the user agent: Edge's reduced form, with the major version of the primary rounds' records (`environment.browserVersion` 156.0.4314.42). 18536: "Add to Edge" there, "Add to Chrome" without it. */
  userAgent: "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/156.0.0.0 Safari/537.36 Edg/156.0.0.0",
  /** No automation drives a box's Edge, so `navigator.webdriver` is false there; Playwright makes it true. 18511: the page's consent script returns at once when it is true. */
  launchOptions: boxesLaunch(["--disable-blink-features=AutomationControlled", ...(isPageClockHeld ? DRAWN_BY_THE_WALK : [])]),
  ...BOXES_LANGUAGE,
};

/** The suite's configuration as a team has it. Nothing here mentions a screen reader. */
export const config: PlaywrightTestConfig = {
  testDir: "./tests",
  fullyParallel: true,
  workers: process.env.WORKERS ? Number(process.env.WORKERS) : 2,
  /**
   * In CI `list` names each test in the log: the dots Playwright adds by itself there do not say which projects ran (A11-921).
   * In a reading that reports to a monitoring store (A11-1062, agreement/monitor/), what each page did is said as it ends. Anywhere else there is no such reporter.
   * Where $CORPUS_FINISHED names a folder (a dev_loop.sh reading), how each page ended is written into it, so that a reading whose first pages all fail alike is ended (A11-1125, agreement/same_failure.py).
   */
  reporter: [...(process.env.CI ? [["list"] as const] : []), ["html", { open: "never" }], ["json", { outputFile: "test-results/report.json" }], ...(process.env.FORESAY_EVENTS ? [["./tests/corpus/progress.ts"] as const] : []), ...(process.env.CORPUS_FINISHED ? [["./tests/corpus/finished-pages.ts"] as const] : [])],
  /** never reuse a server: one already on the port (a pinned port a stale server holds) stops the run, it is not tested in place of this checkout's pages */
  webServer: { command: "node serve.mjs", url: `${origin}/index.html`, env: { PORT: port }, reuseExistingServer: false },
  /** The fleet's browser is launched with --force-prefers-reduced-motion (screenreader-worker src/clean-capture.ts CALM_LAUNCH_ARGS), so a page reads this preference there and so it does here (A11-770, 18501: a carousel that starts paused when it is set). */
  use: { baseURL: origin, reducedMotion: "reduce" },
  projects: [
    { name: "fixtures", testDir: "./tests/fixtures" },
    // contexts the suite opens itself (`browser.newContext()`): the DevTools tree serves them like any other page (A11-229)
    { name: "contexts", testDir: "./tests/contexts" },
    // pages written for the faults the agreement measurement attributed to the middleware (A11-234): one test for each, recorded and replayed in middleware/runtime
    { name: "misses", testDir: "./tests/misses" },
    // a frame of another site that is a process of its own (A11-742, step 3): the headless shell puts it in the page's process unless site isolation is asked for
    { name: "site-isolation", testDir: "./tests/site-isolation", use: { launchOptions: { args: ["--site-per-process"] } } },
    // A walk of 160 Tabs at TAB_PACE_MS is 48 s of waiting, and a page drawn again is waited for up to 30 s and scrolled twice (A11-875): corpus, banner and structure have 90 s more than the 180 s they had.
    // the window a box's Edge opens a page in (innerWidth x innerHeight), which the walk then resizes to the one the box reads it in (as-captured.ts, A11-1235), so that what is on the screen when a stop is read is what was on its screen (A11-644):
    // a page is set to the size its fleet records say (corpus.spec.ts), and a page whose records say none is read at the size today's records hold, innerWidth 1896 x innerHeight 988 (A11-1235; 1904 x 1041 from an earlier launch, A11-764), and not 1008 x 729, which 22 of the first set's records were not.
    { name: "corpus", testDir: "./tests/corpus", timeout: 270_000, use: { ...BOXES_EDGE, viewport: { width: 1896, height: 988 } } },
    // the corpus walk with each page's consent banner dismissed first, as a team's own suite would (A11-583): the setup dismisses and keeps the browser's memory of it, the walk loads the page with it
    { name: "banner-setup", testDir: "./tests/banner", testMatch: "dismiss.setup.ts", timeout: 180_000 },
    { name: "banner", testDir: "./tests/banner", testMatch: "banner-held.spec.ts", dependencies: ["banner-setup"], timeout: 270_000, use: { viewport: { width: 1008, height: 729 }, storageState: STATE } },
    // the same walk on table- and list-heavy pages (A11-229, step 2: results/tree-source-structure/rule.md)
    { name: "structure", testDir: "./tests/structure", timeout: 270_000, use: { viewport: { width: 1008, height: 729 } } },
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
