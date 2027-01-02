/**
 * The browser a session without Playwright runs in: one the person has installed. Foresay downloads none, and does not search Playwright's cache.
 * The one named (`--browser`, then `FORESAY_BROWSER`) is used or refused. With none named, the first compatible of Chrome, Chromium and Edge is used.
 */
import { spawnSync } from "node:child_process";
import { closeSync, openSync, readSync, realpathSync, statSync } from "node:fs";
import { homedir } from "node:os";
import { join, resolve } from "node:path";

import { loadSupported } from "../supported.ts";
import type { SupportedVersions } from "../supported.types.ts";
import type { BrowserLookup, BrowserSearch, Criteria, FindBrowserOptions, Judged, VersionAnswer } from "./browsers.types.ts";

/** The hosts there is a prediction runtime for (`bundle/build.sh`). */
const RUNTIME_PLATFORMS = ["linux-x64", "linux-arm64", "darwin-arm64"];

/** In the order they are preferred: the names looked for on the `PATH`, the file under `/opt`, and the macOS application. */
const FAMILIES = [
  { names: ["google-chrome-stable", "google-chrome"], opt: "/opt/google/chrome/chrome", app: "Google Chrome" },
  { names: ["chromium", "chromium-browser"], opt: "/opt/chromium/chrome", app: "Chromium" },
  { names: ["microsoft-edge-stable", "microsoft-edge"], opt: "/opt/microsoft/msedge/msedge", app: "Microsoft Edge" },
];

/** `Google Chrome 161.0.8219.4`, `Chromium 153.0.8010.12 built on Debian`, `Microsoft Edge 156.0.3179.54`: a name Foresay knows, then the Chromium build. */
const VERSION_LINE = /^((?:Google Chrome(?: for Testing| Beta| Dev)?|Chromium|Microsoft Edge(?: Beta| Dev)?))\s+(\d+\.\d+\.\d+\.\d+)/;

/** A script with a line that runs `/snap/bin/`, not one that only names it, as one adding it to its `PATH` does. */
const RUNS_A_SNAP = /^#![\s\S]*?\n[ \t]*(?:exec[ \t]+)?\/snap\/bin\//;

const NAME_ONE = "give the path of Chrome, Chromium or Edge in FORESAY_BROWSER (or to `foresay open` with --browser)";

export function findBrowser({ browser, lookup = hostLookup(), supported }: FindBrowserOptions = {}): BrowserSearch {
  const host = `${lookup.platform}-${lookup.arch}`;
  if (!RUNTIME_PLATFORMS.includes(host)) return refused(`there is no prediction runtime for ${host}. Run Foresay on ${RUNTIME_PLATFORMS.join(", ")}`);
  const oldest = oldestMajor(supported ?? loadSupported().list);
  const named = browser ?? lookup.env.FORESAY_BROWSER;
  if (named) return check(resolve(named), { lookup, oldest, chosenBy: browser ? "--browser" : "FORESAY_BROWSER" });
  return search({ lookup, oldest, chosenBy: "search" });
}

function search(criteria: Criteria): BrowserSearch {
  const { lookup } = criteria;
  const installed = candidates(lookup).filter((candidate) => lookup.isFile(candidate));
  const problems: string[] = [];
  for (const path of installed) {
    const found = usableOr(problems, check(path, criteria));
    if (found) return found;
  }
  return nothingUsable(problems, lookup.platform);
}

/** `found` if it is a browser, else nothing, with its problem added to `problems`. */
function usableOr(problems: string[], found: BrowserSearch): BrowserSearch | null {
  if (found.browser) return found;
  problems.push(found.problem);
  return null;
}

function nothingUsable(problems: string[], platform: string): BrowserSearch {
  if (problems.length > 0) return refused(`no installed browser can be used. ${[...new Set(problems)].join(" ").replace(/\.$/, "")}`);
  const looked = platform === "darwin" ? "/Applications and ~/Applications" : "the PATH and /opt";
  return refused(`no Chrome, Chromium or Edge is installed where Foresay looks (${looked}). Install Google Chrome, or ${NAME_ONE}`);
}

function candidates({ platform, env, home }: BrowserLookup): string[] {
  if (platform === "darwin") return FAMILIES.flatMap(({ app }) => ["/Applications", join(home, "Applications")].map((folder) => join(folder, `${app}.app`, "Contents", "MacOS", app)));
  const folders = (env.PATH ?? "").split(":").filter(Boolean).map((folder) => resolve(folder));
  return FAMILIES.flatMap(({ names, opt }) => [...names.flatMap((name) => folders.map((folder) => join(folder, name))), opt]);
}

/** Whether the browser at `path`, come by as `chosenBy`, can be used, with `lookup` to read it and `oldest` the oldest major it may be. A snap is refused before it is started, because the snap's stand-in can ask to install the snap. */
function check(path: string, { lookup, oldest, chosenBy }: Criteria): BrowserSearch {
  const at = chosenBy === "search" ? path : `${path} (from ${chosenBy})`;
  if (!lookup.isFile(path)) return refused(`${at} is not a file: ${NAME_ONE} (on macOS it is inside the application, in Contents/MacOS)`);
  if (isSnap(path, lookup)) return refused(`${at} is a snap, whose confinement hides the profile folder Foresay reads. Install Google Chrome's own package, or ${NAME_ONE}`);
  const answer = lookup.version(path);
  if (answer.status !== 0) return refused(`${at} does not start: ${answer.out}. Install the libraries it needs, or ${NAME_ONE}`);
  return judge(answer.out, { at, oldest, path, chosenBy });
}

function judge(said: string, { at, oldest, path, chosenBy }: Judged): BrowserSearch {
  const [, name, build] = VERSION_LINE.exec(said) ?? [];
  if (!name || !build) return refused(`${at} is not Chrome, Chromium or Edge: --version says "${said}". ${capitalised(NAME_ONE)}`);
  if (majorOf(build) < oldest) return refused(`${at} is an unsupported build, ${name} ${build}: Foresay needs Chromium ${oldest} or later. Update it, or ${NAME_ONE}`);
  return { browser: { path, name, build, chosenBy }, problem: null };
}

/** Whether `path` is a snap, or leads to one, as `lookup` reads it. Ubuntu's `chromium-browser` is a script that runs the snap, so the start of the file is read too. */
function isSnap(path: string, lookup: BrowserLookup): boolean {
  const target = lookup.realPath(path);
  return [path, target].some((at) => at.startsWith("/snap/")) || target === "/usr/bin/snap" || RUNS_A_SNAP.test(lookup.head(path));
}

/** The oldest Chromium on the measured list, whose `builds` an unreadable list leaves empty: that sets no floor. */
export function oldestMajor({ builds }: SupportedVersions): number {
  return builds.length > 0 ? Math.min(...builds.map((b) => majorOf(b.chromium))) : 0;
}

export const majorOf = (build: string): number => Number(build.split(".", 1)[0]);
const refused = (problem: string): BrowserSearch => ({ browser: null, problem: `${problem}.` });
const capitalised = (text: string): string => text.charAt(0).toUpperCase() + text.slice(1);

/** The machine this process runs on: its `environment`, `platform` and `arch` unless others are given. */
export function hostLookup(environment: NodeJS.ProcessEnv = process.env, platform: string = process.platform, arch: string = process.arch): BrowserLookup {
  return {
    platform, arch, env: { PATH: environment.PATH, FORESAY_BROWSER: environment.FORESAY_BROWSER }, home: homedir(),
    isFile: isFileOnDisk,
    realPath: (path) => realpathSync(path),
    head: headOf,
    version: (executable) => browserVersion(executable, 20_000),
  };
}

/** Whether `path` is a file. A folder of the `PATH` that may not be entered holds nothing that can be started. */
function isFileOnDisk(path: string): boolean {
  try { return statSync(path).isFile(); } catch { return false; }
}

/** The start of the file at `path`, and nothing of one that may be started and not read. */
function headOf(path: string): string {
  try { return firstBytes(path); } catch { return ""; }
}

function firstBytes(path: string): string {
  const start = Buffer.alloc(4096);
  const file = openSync(path, "r");
  try { return start.toString("utf8", 0, readSync(file, start)); } finally { closeSync(file); }
}

/** The first line of what `executable` answers to `--version`, or of what stopped it; after `timeout` milliseconds, if one is given, it is stopped. */
export function browserVersion(executable: string, timeout?: number): VersionAnswer {
  const run = spawnSync(executable, ["--version"], { encoding: "utf8", timeout });
  return { status: run.status, out: (run.stdout || run.stderr || String(run.error ?? "")).trim().split("\n", 1)[0] ?? "" };
}
