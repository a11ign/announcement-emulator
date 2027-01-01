import type { BrowserLookup } from "./browsers/browsers.types.ts";
import type { SupportedVersions } from "./supported.types.ts";

export interface DoctorOptions {
  env?: NodeJS.ProcessEnv;
  /** The host a run would be on: it says which of the listed readings speaks for it. */
  platform?: string;
  arch?: string;
  /** What the search for a browser reads; this machine unless a test says otherwise. */
  lookup?: BrowserLookup;
  supported?: SupportedVersions;
  /** Where the list is read from when `supported` is not given (the package's own, unless a test says otherwise). */
  supportedUrl?: URL;
  log?: (line: string) => void;
}

export type Log = (line: string) => void;

export interface Where {
  log: Log; fail: Log;
}

/** What a test runner's own checks add to `doctor`, said in `where` and held against `list`. */
export type ProjectCheck = (list: SupportedVersions, where: Where) => void;
