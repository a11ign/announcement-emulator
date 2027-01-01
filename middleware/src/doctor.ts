import { spawnSync } from "node:child_process";

import { findBrowser, hostLookup } from "./browsers/browsers.ts";
import { BundleMissing, findBundle, layout, platformId, readManifest } from "./bundle.ts";
import type { DoctorOptions, Log, ProjectCheck, Where } from "./doctor.types.ts";
import { readPins } from "./pins.ts";
import { agreementFor, loadSupported } from "./supported.ts";
import type { SupportedVersions } from "./supported.types.ts";

/**
 * Says what Foresay will run in, and whether that is measured: the runtime, and the installed browser a session would use. In a test runner's project its own checks, `project`, are said too
 * (for Playwright, playwright-doctor.ts). It exits 0 for a build that is not listed, because that build runs (its report says "agreement not measured"); it fails for what stops a run: what
 * `project` fails, no runtime bundle, no Python, and, with no `project`, no usable browser. `options` replaces what it reads of the machine.
 */
export function doctor(options: DoctorOptions = {}, project?: ProjectCheck): number {
  const log = options.log ?? ((line: string) => console.log(line));
  let failed = 0;
  const fail = (line: string) => { failed += 1; log(`FAIL ${line}`); };
  checkAll(options, { log, fail }, project);
  return failed ? 1 : 0;
}

/** Every check `options` asks for, and those of `project`, said in `where`. A missing browser fails nothing in a test runner's project: a team whose tests run today needs none of its own. */
function checkAll(options: DoctorOptions, where: Where, project: ProjectCheck | undefined): void {
  const { version } = readPins();
  where.log(`package ${version}, platform ${platformId()}`);
  const list = supportedList(options, where.fail);
  project?.(list, where);
  checkBundle(findBundle(version, options.env ?? process.env), version, where);
  checkBrowser(list, options, project ? { log: where.log, fail: where.log } : where);
}

function supportedList({ supported, supportedUrl }: DoctorOptions, fail: Log): SupportedVersions {
  if (supported) return supported;
  const { list, error } = loadSupported(supportedUrl);
  if (error) fail(`the package's supported-versions.json ${error}. Reinstall the package`);
  return list;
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
