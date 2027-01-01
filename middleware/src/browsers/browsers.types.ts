import type { SupportedVersions } from "../supported.types.ts";

/** What finding a browser reads of the machine: the tests give a made-up one, so that Linux and macOS are both held on one host. */
export interface BrowserLookup {
  platform: string;
  arch: string;
  /** The two variables a search reads, and no other: what it finds is printed, and the rest of an environment can hold secrets. */
  env: SearchEnvironment;
  home: string;
  /** Whether `path` is a file, through any link. */
  isFile: (path: string) => boolean;
  /** Where `path` leads once every link is followed. */
  realPath: (path: string) => string;
  /** The start of the file at `path`, enough to read a wrapper script. */
  head: (path: string) => string;
  /** Starts the browser to ask its version. */
  version: (executable: string) => VersionAnswer;
}

export type SearchEnvironment = { PATH?: string; FORESAY_BROWSER?: string; };

/** What `--version` answered: its exit status and its first line. */
export type VersionAnswer = { status: number | null; out: string; };

/** Assertions a test runs while something it must undo is in place. */
export type Check = () => void;

/** What a browser is held to, and how it was come by. */
export type Criteria = { lookup: BrowserLookup; oldest: number; chosenBy: Browser["chosenBy"]; };

/** A browser that has answered: `at` is how a message names it. */
export type Judged = { at: string; path: string; oldest: number; chosenBy: Browser["chosenBy"]; };

export interface FindBrowserOptions {
  /** The executable the person named on the command line, which comes before `FORESAY_BROWSER` and before any search. */
  browser?: string;
  lookup?: BrowserLookup;
  /** The measured list, whose oldest build is the oldest a browser may be; the package's own unless a test gives one. */
  supported?: SupportedVersions;
}

export interface Browser {
  path: string;
  /** What `--version` calls it, such as `Google Chrome`. */
  name: string;
  /** Its Chromium build, `a.b.c.d`. */
  build: string;
  chosenBy: "--browser" | "FORESAY_BROWSER" | "search";
}

/** The browser to use, or why there is none and what to do about it. */
export type BrowserSearch = { browser: Browser; problem: null; } | { browser: null; problem: string; };
