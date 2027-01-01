import assert from "node:assert/strict";
import { chmodSync, mkdirSync, mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";

import type { BrowserLookup } from "./browsers/browsers.types.ts";
import { doctor } from "./doctor.ts";
import type { DoctorOptions, ProjectCheck } from "./doctor.types.ts";
import type { SupportedVersions } from "./supported.types.ts";

const listed: SupportedVersions = { builds: [{ chromium: "153.0.8010.12", playwright: ["1.63.0"], measured: { "devtools-linux": { agreement: 0.85, units: 1100, date: "2026-10-26", figure: "middleware/results/playwright-versions/153.0.8010.12/devtools-linux/" } } }] };

function run(over: DoctorOptions = {}, project?: ProjectCheck) {
  const lines: string[] = [];
  const code = doctor({ env: { ANNOUNCEMENT_EMULATOR_BUNDLE: bundle() }, supported: { builds: [] }, lookup: machine(), log: (line) => { lines.push(line); }, ...over }, project);
  return { code, text: lines.join("\n") };
}

/** A machine with Chrome of `build` installed, or, with `null`, no browser. */
function machine(build: string | null = "161.0.8219.4"): BrowserLookup {
  return {
    platform: "linux", arch: "x64", env: {}, home: "/home/dev", isFile: (path) => build !== null && path === "/opt/google/chrome/chrome", realPath: (path) => path, head: () => "",
    version: () => ({ status: 0, out: `Google Chrome ${build}` }),
  };
}

/** A bundle that `findBundle` finds and whose Python starts. */
function bundle(): string {
  const directory = mkdtempSync(join(tmpdir(), "ae-doctor-"));
  mkdirSync(join(directory, "python", "bin"), { recursive: true });
  writeFileSync(join(directory, "python", "bin", "python3"), "#!/bin/sh\necho 3.13.16\n");
  chmodSync(join(directory, "python", "bin", "python3"), 0o755);
  writeFileSync(join(directory, "bundle.json"), JSON.stringify({ name: "b", platform: "linux-x64", nvda: { release: "release-2026.3.2", commit: "4bdd1e4c" }, chromiumTables: "155.0.8059.84", python: "3.13.16", commit: "abc" }));
  return directory;
}

const noRuntime = { ANNOUNCEMENT_EMULATOR_BUNDLE: join(tmpdir(), "no-such-bundle") };

test("with no Playwright, doctor checks the runtime and the installed browser, and says nothing of Playwright's", () => {
  const { code, text } = run({ supported: listed, platform: "linux", arch: "x64" });
  assert.equal(code, 0, text);
  assert.match(text, /^browser without Playwright: Google Chrome 161\.0\.8219\.4 at \/opt\/google\/chrome\/chrome \(chosen by search\)$/m);
  assert.match(text, /^ {2}agreement not measured for Chromium 161\.0\.8219\.4$/m);
  assert.match(text, /^ok {3}python: 3\.13\.16$/m);
  assert.doesNotMatch(text, /^(Playwright|Chromium \d|headless shell|supported:|tree source)/m);
});

test("the browser's agreement line is for the host it was found on, not this machine", () => {
  const onArm = { ...machine("153.0.8010.12"), arch: "arm64" };
  const { text } = run({ supported: listed, lookup: onArm });
  assert.match(text, /^ {2}agreement not measured for Chromium 153\.0\.8010\.12$/m);
});

test("with no Playwright, a missing browser, an unsupported build and a missing runtime each fail doctor and say what to do", () => {
  const missing = run({ lookup: machine(null) });
  assert.equal(missing.code, 1);
  assert.match(missing.text, /^FAIL browser without Playwright: no Chrome, Chromium or Edge is installed.*Install Google Chrome, or give the path/m);
  const old = run({ supported: listed, lookup: machine("120.0.1.2") });
  assert.equal(old.code, 1);
  assert.match(old.text, /^FAIL browser without Playwright: .*unsupported build.*needs Chromium 153 or later\. Update it/m);
  const bare = run({ env: noRuntime });
  assert.equal(bare.code, 1);
  assert.match(bare.text, /^FAIL foresay: no runtime bundle .*Run: npx foresay install$/m);
});

test("with no lookup given, doctor searches this machine as `env` says", () => {
  const folder = mkdtempSync(join(tmpdir(), "ae-doctor-browser-"));
  const browser = join(folder, "chrome");
  writeFileSync(browser, "#!/bin/sh\necho 'Google Chrome 161.0.8219.4'\n", { mode: 0o755 });
  const environment = { ANNOUNCEMENT_EMULATOR_BUNDLE: bundle(), FORESAY_BROWSER: browser };
  const { text } = run({ lookup: undefined, env: environment, platform: "linux", arch: "x64" });
  assert.ok(text.includes(`browser without Playwright: Google Chrome 161.0.8219.4 at ${browser} (chosen by FORESAY_BROWSER)`), text);
});

test("doctor no longer runs a browser of the bundle's: it checks the bundle's Python and names the Chromium its tables came from", () => {
  const { text } = run();
  assert.match(text, /Chromium 155\.0\.8059\.84 mapping tables/);
  assert.match(text, /^ok {3}python: 3\.13\.16$/m);
  assert.doesNotMatch(text, /chrome --version|ok {3}chrome/);
});

test("a supported-versions list that is broken fails doctor and says the package is to be reinstalled", () => {
  const broken = run({ supported: undefined, supportedUrl: new URL("file:///no/such/list.json") });
  assert.equal(broken.code, 1);
  assert.match(broken.text, /^FAIL the package's supported-versions\.json could not be read: .*Reinstall the package$/m);
  const sound = run({ supported: undefined });
  assert.equal(sound.code, 0, "the list the package ships is sound");
  assert.doesNotMatch(sound.text, /supported-versions\.json/);
});

test("a test runner's checks are said after the package and before the runtime, and what they fail fails doctor", () => {
  const { code, text } = run({}, (list, where) => { where.log(`runner's line over ${list.builds.length} builds`); where.fail("runner's failure"); });
  assert.equal(code, 1);
  assert.match(text, /^package \S+, platform \S+\nrunner's line over 0 builds\nFAIL runner's failure\nbundle /);
});

test("in a test runner's project a missing browser is said and fails nothing", () => {
  const { code, text } = run({ lookup: machine(null) }, () => {});
  assert.equal(code, 0, text);
  assert.match(text, /^browser without Playwright: no Chrome, Chromium or Edge is installed/m);
  assert.doesNotMatch(text, /^FAIL/m);
});
