import type { DoctorOptions, SupportedVersions, Where } from "@a11ign/foresay/integration";

import type { PlaywrightChromium } from "./playwright-chromium.types.ts";

export interface PlaywrightDoctorOptions extends DoctorOptions {
  /** Where the team's `@playwright/test` is resolved from: the directory the command is run in. */
  from?: string;
  playwright?: PlaywrightFound;
  /** Starts a browser to ask its version; the tests give it a made-up one. */
  version?: (executable: string) => { status: number | null; out: string; };
}

/** The project's Playwright: what it says of its Chromium, installed but not readable, or not there. */
export type PlaywrightFound = PlaywrightChromium | "unreadable" | "absent";

/** What the Playwright part of `doctor` works from. */
export type PlaywrightCheck = { list: SupportedVersions; options: PlaywrightDoctorOptions; where: Where; };
