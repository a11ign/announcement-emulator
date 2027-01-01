import type { BrowserLookup } from "./browsers/browsers.types.ts";
import type { PlaywrightChromium } from "./playwright-chromium.types.ts";
import type { SupportedVersions } from "./supported.types.ts";

export interface DoctorOptions {
  /** Where the team's `@playwright/test` is resolved from: the directory the command is run in. */
  from?: string;
  env?: NodeJS.ProcessEnv;
  /** The host a run would be on: it says which of the listed readings speaks for it. */
  platform?: string;
  arch?: string;
  playwright?: PlaywrightFound;
  /** What the search for a browser reads; this machine unless a test says otherwise. */
  lookup?: BrowserLookup;
  /** Starts a browser to ask its version; the tests give it a made-up one. */
  version?: (executable: string) => { status: number | null; out: string; };
  supported?: SupportedVersions;
  /** Where the list is read from when `supported` is not given (the package's own, unless a test says otherwise). */
  supportedUrl?: URL;
  log?: (line: string) => void;
}

export type Log = (line: string) => void;

export interface Where {
  log: Log; fail: Log;
}

/** The project's Playwright: what it says of its Chromium, installed but not readable, or not there. */
export type PlaywrightFound = PlaywrightChromium | "unreadable" | "absent";

/** What the Playwright part of `doctor` works from. */
export type PlaywrightCheck = { list: SupportedVersions; options: DoctorOptions; where: Where; };
