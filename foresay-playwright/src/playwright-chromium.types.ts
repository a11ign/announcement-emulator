export interface Fake {
  version: string; chromium: [string, string]; shell: [string, string] | null; install: "both" | "shell" | "none";
}

/** A browser build Playwright ships: the revision it downloads and the Chromium build that revision is. */
export interface ShippedBrowser { revision: string; build: string; }

/** What the team's own Playwright says about the Chromium it installs, read once and shared by the config, the reporter and `doctor`. */
export interface PlaywrightChromium {
  /** `@playwright/test`'s version. */
  version: string;
  /** The full Chromium (`npx playwright install chromium`), from `playwright-core/browsers.json`. */
  chromium: ShippedBrowser;
  /** The headless shell, which Playwright 1.49 and later runs for a headless launch with no channel; null where `browsers.json` has none. */
  headlessShell: ShippedBrowser | null;
  /** Where the full Chromium is looked for (`chromium.executablePath()`), and whether it and the headless shell are there. */
  executablePath: string | null;
  fullInstalled: boolean;
  shellInstalled: boolean;
}

export interface BrowsersJson {
  browsers: { name: string; revision: string; browserVersion?: string; }[];
}

export type LocatePlaywrightResult = { version: string; corePackage: string; };

export type WithVersion = { version: string; };

export type InstalledAtResult = { fullInstalled: boolean; shellInstalled: boolean; };

export type ExecutablePathOfCore = { chromium?: { executablePath?: () => string; }; };
