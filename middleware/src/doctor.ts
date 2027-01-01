import { spawnSync } from "node:child_process";

import { browserVersion, findBrowser, hostLookup } from "./browsers/browsers.ts";
import { BundleMissing, findBundle, layout, platformId, readManifest } from "./bundle.ts";
import type { DoctorOptions, Log, PlaywrightCheck, PlaywrightFound, Where } from "./doctor.types.ts";
import { readPins } from "./pins.ts";
import { playwrightResolves, readPlaywright } from "./playwright-chromium.ts";
import type { PlaywrightChromium } from "./playwright-chromium.types.ts";
import { agreementFor, buildFor, loadSupported, percent, SOURCE_KEYS } from "./supported.ts";
import type { SupportedBuild, SupportedVersions } from "./supported.types.ts";

/**
 * Says what Foresay will run in, and whether that is measured. In a Playwright project: the team's Playwright, the Chromium its `browsers.json` names and whether it is installed, whether that
 * build is on the supported list (and its figures if it is), and where the tree comes from. In every project: the runtime, and the installed browser a session without Playwright would use.
 * It exits 0 for a build that is not listed, because that build runs (its report says "agreement not measured"); it fails for what stops a run: no Chromium installed for the project's
 * Playwright, no runtime bundle, no Python, and, where there is no Playwright, no usable browser. `options` replaces what it reads of the machine.
 */
export function doctor(options: DoctorOptions = {}): number {
  const log = options.log ?? ((line: string) => console.log(line));
  let failed = 0;
  const fail = (line: string) => { failed += 1; log(`FAIL ${line}`); };
  checkAll(options, { log, fail });
  return failed ? 1 : 0;
}

/** Every check `options` asks for, said in `where`. A missing browser fails nothing in a Playwright project: a team whose tests run today needs none of its own. */
function checkAll(options: DoctorOptions, where: Where): void {
  const { version } = readPins();
  where.log(`package ${version}, platform ${platformId()}`);
  const playwright = options.playwright ?? projectPlaywright(options.from);
  const list = supportedList(options, where.fail);
  if (playwright !== "absent") checkPlaywright(playwright, { list, options, where });
  checkBundle(findBundle(version, options.env ?? process.env), version, where);
  checkBrowser(list, options, playwright === "absent" ? where : { log: where.log, fail: where.log });
}

function projectPlaywright(from?: string): PlaywrightFound {
  const directories = from ? [from] : [];
  return readPlaywright(...directories) ?? (playwrightResolves(...directories) ? "unreadable" : "absent");
}

function supportedList({ supported, supportedUrl }: DoctorOptions, fail: Log): SupportedVersions {
  if (supported) return supported;
  const { list, error } = loadSupported(supportedUrl);
  if (error) fail(`the package's supported-versions.json ${error}. Reinstall the package`);
  return list;
}

function checkPlaywright(playwright: PlaywrightChromium | "unreadable", { list, options, where }: PlaywrightCheck): void {
  if (playwright === "unreadable") { where.fail("Playwright: @playwright/test is installed here, but its browsers.json could not be read. Run: npm i -D @playwright/test"); return; }
  reportPlaywright(playwright, list, where);
  reportThisHost(playwright.chromium.build, { list, options, where });
  if (playwright.fullInstalled && playwright.executablePath) checkStarts(playwright.executablePath, options.version ?? browserVersion, where);
}

/** A listed build has figures, and none of them need be this host's: a run on Linux arm64 or Windows says "not measured", so doctor says it too, of `build` by `list`, for the host `options` name, in `where`. */
function reportThisHost(build: string, { list, options, where }: PlaywrightCheck): void {
  const agreement = agreementFor(list, build, options.platform ?? process.platform, options.arch ?? process.arch);
  if (buildFor(list, build) && !agreement.measured) where.log(`this host (${options.platform ?? process.platform}-${options.arch ?? process.arch}): agreement not measured, so a report says "${agreement.line}"`);
}

/**
 * The installed browser, which is not the runtime `foresay install` downloads, held to `list`. It is searched for with `lookup`, or on this machine as `env`, `platform` and `arch` say,
 * and said with `log`, or with `fail` when there is none to use.
 */
function checkBrowser(list: SupportedVersions, { lookup, env, platform, arch }: DoctorOptions, { log, fail }: Where): void {
  const host = lookup ?? hostLookup(env, platform, arch);
  const { browser, problem } = findBrowser({ lookup: host, supported: list });
  if (!browser) { fail(`browser without Playwright: ${problem}`); return; }
  log(`browser without Playwright: ${browser.name} ${browser.build} at ${browser.path} (chosen by ${browser.chosenBy})`);
  log(`  ${agreementFor(list, browser.build, host.platform, host.arch).line}`);
}

function checkBundle(bundle: string | null, version: string, { log, fail }: Where): void {
  if (!bundle) { fail(new BundleMissing(version).message); return; }
  const manifest = readManifest(bundle);
  log(`bundle ${bundle}\nNVDA ${manifest.nvda.release} (${manifest.nvda.commit})  Chromium ${manifest.chromiumTables} mapping tables  Python ${manifest.python}  commit ${manifest.commit}`);
  const out = spawnSync(layout(bundle).python, ["-I", "-c", "import sys; print(sys.version.split()[0])"], { encoding: "utf8" });
  if (out.status === 0) log(`ok   python: ${out.stdout.trim()}`); else fail(`python: ${(out.stdout || out.stderr || String(out.error)).trim().split("\n", 1)[0]}`);
}

/**
 * Starts the browser Playwright installed, `executable`, by asking its `version`: a minimal host without the libraries it needs is found here, and not by every test failing at launch
 * (Playwright's `--with-deps` installs them). `log` says that it starts and `fail` that it does not.
 */
function checkStarts(executable: string, version: NonNullable<DoctorOptions["version"]>, { log, fail }: Where): void {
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
