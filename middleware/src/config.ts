import { fileURLToPath } from "node:url";
import type { PlaywrightTestConfig, ReporterDescription } from "@playwright/test";
import { BundleMissing, findBundle } from "./bundle.ts";
import { browserArgs } from "./launch.ts";
import { readPins } from "./pins.ts";
import { readRun, type RunEnv } from "./run.ts";
import { checkViewport, FLEET_VIEWPORT, type Viewport } from "./viewport.ts";

export interface Options {
  /** Run the structural sweep at each new state (default true). */
  sweeps?: boolean;
  /** Check every incremental read of a page's accessibility tree against one made from scratch, and say where they differ (the tests turn it on). */
  verify?: boolean;
  /**
   * Move the test's focus to where NVDA's Tab would go (default false). NVDA does not send the browser a Tab it takes over (from the top of a page, after `Control+Home`, or past a focus trap): it focuses the element itself.
   * With this on, such a Tab is held in the page until that element has the focus, so the page's focus handlers run and the test goes on from there. Off, the test's browser is left alone and the report only notes the difference.
   */
  followNvdaFocus?: boolean;
  /**
   * Let Foresay scroll the page to read its lists as NVDA does (default false), where a test calls `readListsAsNvda(page)`. NVDA scrolls each thing its quick-navigation keys land on into view, so a page that adds,
   * enables or disables a control as it scrolls is heard that way. With this on, that call scrolls the page's window and its own scrollers, the page's scroll handlers run, and the scroll is put back before it returns.
   */
  scrollAsNvda?: boolean;
  /**
   * The window a chromium project's pages are laid out in, which changes what NVDA says (what is `off screen`, what a responsive layout shows). The default is the fleet's, 1920 x 1009, the window the agreement is measured at.
   * It is given only to a project that has no `viewport` of its own, a `devices[...]` descriptor's included: a team's own choice is never overridden. `null` leaves Playwright's default (1280 x 720) alone.
   */
  viewport?: Viewport | null;
}

type Use = NonNullable<PlaywrightTestConfig["use"]>;
type Launch = NonNullable<Use["launchOptions"]>;

/**
 * The one line: `export default defineConfig(withAnnouncements(config))`.
 *
 * It adds a reporter (which starts the runtime for each worker and attaches the predicted speech to each test's report), and, for each chromium project, the launch flags the emulator needs.
 * The browser is the team's: whichever one the config launches, Playwright's own Chromium or its headless shell, a channel or an executablePath. The accessibility tree is read through the browser's DevTools port, so
 * nothing here loads an extension, names a browser or changes how a test opens its pages or its contexts. It changes nothing in a test and in no other part of the config, but for the window size below.
 * Firefox and WebKit projects are left alone: the emulator reads Chrome's tree.
 * The one thing it does set is the window size of a chromium project that sets none (`options.viewport`, the fleet's by default), because what NVDA says depends on it.
 */
export function withAnnouncements<T extends PlaywrightTestConfig>(config: T, options: Options = {}): T {
  const { viewport: asked, ...reporterOptions } = options;
  const viewport = asked === undefined ? FLEET_VIEWPORT : asked && checkViewport(asked);
  const pins = readPins();
  const bundle = findBundle(pins.version);
  if (!bundle) throw new BundleMissing(pins.version);
  const run = readRun();
  const reporter = fileURLToPath(new URL("./reporter.mjs", import.meta.url));
  return {
    ...config,
    reporter: [[reporter, { bundle, ...reporterOptions }], ...reportersOf(config)],
    // With no projects the config's `use` is the only place for the flags, whether or not the config has one; a project with none of either is given its own, so that a firefox project beside it inherits none.
    // The window size is put on a project and not on the config's `use` when there are projects, for the same reason.
    use: config.use || !config.projects ? attach(config.use ?? {}, undefined, run, config.projects ? null : viewport) : config.use,
    projects: config.projects?.map((project) => (project.use || !config.use ? { ...project, use: attach(project.use ?? {}, config.use, run, viewport) } : inheriting(project, config.use, run, viewport))),
  };
}

/** A project's `use` over the config's, as Playwright merges them: shallowly, and a value that is undefined does not override. */
function mergedUse(use: Use, inherited: Use | undefined): Use {
  return { ...inherited, ...Object.fromEntries(Object.entries(use).filter(([, value]) => value !== undefined)) };
}

/** `browserName`, or the `defaultBrowserType` a `devices[...]` descriptor carries in its place. */
export function isChromium(use: Use): boolean {
  const { browserName, defaultBrowserType } = use as { browserName?: string; defaultBrowserType?: string };
  const browser = browserName ?? defaultBrowserType;
  return !browser || browser === "chromium";
}

function reportersOf(config: PlaywrightTestConfig): ReporterDescription[] {
  const given = config.reporter;
  if (given === undefined) return [[process.env.CI ? "dot" : "list"]];
  if (typeof given === "string") return [[given] as ReporterDescription];
  if (typeof given[0] === "string") return [given as unknown as ReporterDescription];
  return given as ReporterDescription[];
}

/** Only inside a worker has the reporter published the run, and the worker an index. */
function inWorker(run: RunEnv | null): run is RunEnv {
  return run !== null && !Number.isNaN(workerIndex());
}

function workerIndex(): number {
  return Number(process.env.TEST_PARALLEL_INDEX ?? NaN);
}

/** The window size to give a chromium project: the one asked for, where neither the project nor the config says one of its own. `viewport: null` in a config is a team's own choice too (no emulation), and is kept. */
function windowOf(use: Use, inherited: Use | undefined, viewport: Viewport | null): Pick<Use, "viewport"> {
  const merged = mergedUse(use, inherited);
  return viewport && isChromium(merged) && merged.viewport === undefined ? { viewport } : {};
}

/** A project with no `use` of its own reads the config's whole: it is given a `use` only for the window size, so that it does not hide the config's launch options. */
function inheriting<P extends { use?: Use }>(project: P, inherited: Use, run: RunEnv | null, viewport: Viewport | null): P {
  const size = inWorker(run) ? windowOf({}, inherited, viewport) : {};
  return size.viewport ? { ...project, use: size } : project;
}

/**
 * The `use` of a worker the emulator is attached to: only inside a worker (the reporter has published the run, and the worker has an index) and only for chromium. `inherited` is the config's `use`, which a project's own
 * is read over, so that a project that says nothing of its browser is seen as the config's browser is.
 */
function attach(use: Use, inherited: Use | undefined, run: RunEnv | null, viewport: Viewport | null): Use {
  if (!inWorker(run) || !isChromium(mergedUse(use, inherited))) return use;
  const given: Launch = use.launchOptions ?? {};
  return { ...use, ...windowOf(use, inherited, viewport), launchOptions: { ...given, args: [...(given.args ?? []), ...browserArgs(run.marks[workerIndex()]!)] } };
}
