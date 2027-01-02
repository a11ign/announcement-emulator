import type { Log, ProjectCheck, SupportedBuild, SupportedVersions, Where } from "@a11ign/foresay/integration";
import { agreementFor, browserVersion, buildFor, doctor, percent, SOURCE_KEYS } from "@a11ign/foresay/integration";

import { playwrightResolves, readPlaywright } from "./playwright-chromium.ts";
import type { PlaywrightChromium } from "./playwright-chromium.types.ts";
import type { PlaywrightCheck, PlaywrightDoctorOptions, PlaywrightFound } from "./playwright-doctor.types.ts";

/** `foresay doctor` in a project that may hold Playwright: core's checks (doctor.ts) with the project's Playwright said between them. `options` replaces what it reads of the machine. */
export const playwrightDoctor = (options: PlaywrightDoctorOptions = {}): number => doctor(options, playwrightCheck(options));

/**
 * What `doctor` says of the project's Playwright: its version, the Chromium its `browsers.json` names and whether it is installed and starts, whether that build is on the supported list
 * (and its figures if it is), and where the tree comes from. Nothing where there is no Playwright, and core's checks are then held as in any other project.
 * `options` says which Playwright that is, or where to look for it.
 */
function playwrightCheck(options: PlaywrightDoctorOptions): ProjectCheck | undefined {
  const playwright = options.playwright ?? projectPlaywright(options.from);
  if (playwright === "absent") return undefined;
  return (list, where) => checkPlaywright(playwright, { list, options, where });
}

function projectPlaywright(from?: string): PlaywrightFound {
  const directories = from ? [from] : [];
  return readPlaywright(...directories) ?? (playwrightResolves(...directories) ? "unreadable" : "absent");
}

function checkPlaywright(playwright: PlaywrightChromium | "unreadable", { list, options, where }: PlaywrightCheck): void {
  if (playwright === "unreadable") { where.fail("Playwright: @playwright/test is installed here, but its browsers.json could not be read. Run: npm i -D @playwright/test"); return; }
  reportPlaywright(playwright, list, where);
  reportThisHost(playwright.chromium.build, { list, options, where });
  if (playwright.fullInstalled && playwright.executablePath) checkStarts(playwright.executablePath, options.version ?? browserVersion, where);
}

/** A listed build has figures, and none of them need be this host's: a run on Linux arm64 or Windows says "not measured", so doctor says it too, of `build` by `list`, for the host `options` name, in `where`. */
function reportThisHost(build: string, { list, options, where }: PlaywrightCheck): void {
  const { platform = process.platform, arch = process.arch } = options;
  const agreement = agreementFor(list, build, platform, arch);
  if (buildFor(list, build) && !agreement.measured) where.log(`this host (${platform}-${arch}): agreement not measured, so a report says "${agreement.line}"`);
}

/**
 * Starts the browser Playwright installed, `executable`, by asking its `version`: a minimal host without the libraries it needs is found here, and not by every test failing at launch
 * (Playwright's `--with-deps` installs them). `log` says that it starts and `fail` that it does not.
 */
function checkStarts(executable: string, version: NonNullable<PlaywrightDoctorOptions["version"]>, { log, fail }: Where): void {
  const { status, out } = version(executable);
  if (status === 0) log(`ok   chromium starts: ${out}`); else fail(`chromium does not start: ${out}. On Linux, npx playwright install --with-deps chromium installs the libraries it needs`);
}

function reportPlaywright(playwright: PlaywrightChromium, supported: SupportedVersions, where: Where): void {
  reportInstalled(playwright, where);
  reportListed(buildFor(supported, playwright.chromium.build), playwright.chromium.build, where.log);
  where.log("tree source: the DevTools port, on every platform and in whichever browser a launch gives");
}

function reportInstalled(pw: PlaywrightChromium, { log, fail }: Where): void {
  log(`Playwright ${pw.version}`);
  log(`Chromium ${pw.chromium.build} (revision ${pw.chromium.revision}): ${pw.fullInstalled ? "installed" : "NOT installed"}`);
  log(`headless shell ${pw.headlessShell ? `${pw.headlessShell.build}: ${pw.shellInstalled ? "installed" : "NOT installed"}` : "none (Playwright before 1.49 has none)"}`);
  if (!pw.fullInstalled && !pw.shellInstalled) fail("Chromium: neither the browser nor the headless shell is installed. Run: npx playwright install chromium");
}

/** What the supported list says of `build`, said with `log`: `listed` is its entry, if it has one. */
function reportListed(listed: SupportedBuild | undefined, build: string, log: Log): void {
  if (!listed) { log(`supported: no. Chromium ${build} is not on the list, so a report says "agreement not measured for Chromium ${build}". It runs all the same.`); return; }
  log(`supported: yes, Chromium ${listed.chromium} is on the list (Playwright ${listed.playwright.join(", ")})`);
  for (const key of SOURCE_KEYS) log(figureLine(key, listed.measured[key]));
}

function figureLine(key: string, figure: SupportedBuild["measured"][keyof SupportedBuild["measured"]]): string {
  return figure ? `  ${key}: ${percent(figure.agreement)} of ${figure.units} units, ${figure.date} (${figure.figure})` : `  ${key}: not measured`;
}
