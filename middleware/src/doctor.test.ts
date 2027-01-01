import assert from "node:assert/strict";
import { chmodSync, mkdirSync, mkdtempSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";

import type { BrowserLookup } from "./browsers/browsers.types.ts";
import { doctor } from "./doctor.ts";
import type { PlaywrightChromium } from "./playwright-chromium.types.ts";
import type { SupportedVersions } from "./supported.types.ts";

const pw = (over: Partial<PlaywrightChromium> = {}): PlaywrightChromium => ({
  version: "1.63.0", chromium: { revision: "1243", build: "153.0.8010.12" }, headlessShell: { revision: "1243", build: "153.0.8010.12" }, executablePath: "/x/chromium-1243/chrome", fullInstalled: true, shellInstalled: true, ...over,
});
const listed: SupportedVersions = { builds: [{ chromium: "153.0.8010.12", playwright: ["1.63.0"], measured: { "devtools-linux": { agreement: 0.85, units: 1100, date: "2026-10-26", figure: "middleware/results/playwright-versions/153.0.8010.12/devtools-linux/" } } }] };

function run(over: Parameters<typeof doctor>[0] = {}) {
  const lines: string[] = [];
  const code = doctor({ env: { ANNOUNCEMENT_EMULATOR_BUNDLE: bundle() }, playwright: pw(), supported: { builds: [] }, version: () => ({ status: 0, out: "Chromium 153.0.8010.12" }), lookup: machine(), log: (l) => lines.push(l), ...over });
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

test("doctor prints the team's Playwright and Chromium, which of the browser and the headless shell are installed, and that a listed build is on the list with its figures", () => {
  const { code, text } = run({ supported: listed });
  assert.equal(code, 0);
  assert.match(text, /^Playwright 1\.63\.0$/m);
  assert.match(text, /^Chromium 153\.0\.8010\.12 \(revision 1243\): installed$/m);
  assert.match(text, /^headless shell 153\.0\.8010\.12: installed$/m);
  assert.match(text, /^supported: yes, Chromium 153\.0\.8010\.12 is on the list \(Playwright 1\.63\.0\)$/m);
  assert.match(text, /^ {2}devtools-linux: 85\.0% of 1100 units, 2026-10-26 \(middleware\/results\/playwright-versions\/153\.0\.8010\.12\/devtools-linux\/\)$/m);
  assert.match(text, /^ {2}devtools-macos: not measured$/m);
  assert.doesNotMatch(text, /extension/);
});

test("on a host no listed reading was taken on, doctor says a run there claims no figure; on the host one was, it does not", () => {
  const onArm = run({ supported: listed, platform: "linux", arch: "arm64" });
  assert.equal(onArm.code, 0);
  assert.match(onArm.text, /^this host \(linux-arm64\): agreement not measured, so a report says "agreement not measured for Chromium 153\.0\.8010\.12"$/m);
  assert.doesNotMatch(run({ supported: listed, platform: "linux", arch: "x64" }).text, /this host/);
});

test("a build that is not on the list is not a failure: doctor says its agreement is not measured and exits 0", () => {
  const { code, text } = run();
  assert.equal(code, 0);
  assert.match(text, /supported: no\. Chromium 153\.0\.8010\.12 is not on the list, so a report says "agreement not measured for Chromium 153\.0\.8010\.12"\. It runs all the same\./);
});

test("with the headless shell only, doctor says which is missing and still exits 0: the tree comes through the DevTools port, which the headless shell serves", () => {
  const { code, text } = run({ playwright: pw({ fullInstalled: false }) });
  assert.equal(code, 0);
  assert.match(text, /^Chromium 153\.0\.8010\.12 \(revision 1243\): NOT installed$/m);
  assert.match(text, /^headless shell 153\.0\.8010\.12: installed$/m);
  assert.match(text, /^tree source: the DevTools port, on every platform and in whichever browser a launch gives$/m);
});

test("with no Chromium at all doctor fails and says the command that fixes it", () => {
  const { code, text } = run({ playwright: pw({ fullInstalled: false, shellInstalled: false }) });
  assert.equal(code, 1);
  assert.match(text, /^FAIL Chromium: neither the browser nor the headless shell is installed\. Run: npx playwright install chromium$/m);
});

const noRuntime = { ANNOUNCEMENT_EMULATOR_BUNDLE: join(tmpdir(), "no-such-bundle") };

test("with no Playwright, doctor checks the runtime and the installed browser, and says nothing of Playwright's", () => {
  const { code, text } = run({ playwright: "absent", supported: listed, platform: "linux", arch: "x64" });
  assert.equal(code, 0, text);
  assert.match(text, /^browser without Playwright: Google Chrome 161\.0\.8219\.4 at \/opt\/google\/chrome\/chrome \(chosen by search\)$/m);
  assert.match(text, /^ {2}agreement not measured for Chromium 161\.0\.8219\.4$/m);
  assert.match(text, /^ok {3}python: 3\.13\.16$/m);
  assert.doesNotMatch(text, /^(Playwright|Chromium \d|headless shell|supported:|tree source)/m);
});

test("the browser's agreement line is for the host it was found on, not this machine", () => {
  const onArm = { ...machine("153.0.8010.12"), arch: "arm64" };
  const { text } = run({ playwright: "absent", supported: listed, lookup: onArm });
  assert.match(text, /^ {2}agreement not measured for Chromium 153\.0\.8010\.12$/m);
});

test("with no Playwright, a missing browser, an unsupported build and a missing runtime each fail doctor and say what to do", () => {
  const missing = run({ playwright: "absent", lookup: machine(null) });
  assert.equal(missing.code, 1);
  assert.match(missing.text, /^FAIL browser without Playwright: no Chrome, Chromium or Edge is installed.*Install Google Chrome, or give the path/m);
  const old = run({ playwright: "absent", supported: listed, lookup: machine("120.0.1.2") });
  assert.equal(old.code, 1);
  assert.match(old.text, /^FAIL browser without Playwright: .*unsupported build.*needs Chromium 153 or later\. Update it/m);
  const bare = run({ playwright: "absent", env: noRuntime });
  assert.equal(bare.code, 1);
  assert.match(bare.text, /^FAIL foresay: no runtime bundle .*Run: npx foresay install$/m);
});

test("in a Playwright project a missing browser is said and fails nothing, so a team that passes today still does", () => {
  const { code, text } = run({ lookup: machine(null) });
  assert.equal(code, 0, text);
  assert.match(text, /^browser without Playwright: no Chrome, Chromium or Edge is installed/m);
  assert.doesNotMatch(text, /^FAIL/m);
});

test("the host in the line is the one the run would be on: the platform given, and this machine's architecture where none is", () => {
  const { text } = run({ supported: listed, platform: "darwin" });
  assert.match(text, new RegExp(String.raw`^this host \(darwin-${process.arch}\): agreement not measured`, "m"));
});

test("the directory given is where Playwright is looked for: one that holds an unreadable Playwright fails, one that holds none is a project without it", () => {
  const holding = unreadablePlaywright();
  assert.match(run({ playwright: undefined, from: holding }).text, /^FAIL Playwright: @playwright\/test is installed here/m);
  const empty = mkdtempSync(join(tmpdir(), "ae-doctor-bare-"));
  assert.doesNotMatch(run({ playwright: undefined, from: empty }).text, /^(FAIL )?Playwright[: ]/m);
});

/** A directory with a `@playwright/test` that says nothing of its Chromium. */
function unreadablePlaywright(): string {
  const directory = mkdtempSync(join(tmpdir(), "ae-doctor-project-"));
  const installed = join(directory, "node_modules", "@playwright", "test");
  mkdirSync(installed, { recursive: true });
  writeFileSync(join(installed, "package.json"), JSON.stringify({ name: "@playwright/test" }));
  return directory;
}

test("with no lookup given, doctor searches this machine as `env` says", () => {
  const folder = mkdtempSync(join(tmpdir(), "ae-doctor-browser-"));
  const browser = join(folder, "chrome");
  writeFileSync(browser, "#!/bin/sh\necho 'Google Chrome 161.0.8219.4'\n", { mode: 0o755 });
  const environment = { ANNOUNCEMENT_EMULATOR_BUNDLE: bundle(), FORESAY_BROWSER: browser };
  const { text } = run({ lookup: undefined, env: environment, platform: "linux", arch: "x64" });
  assert.ok(text.includes(`browser without Playwright: Google Chrome 161.0.8219.4 at ${browser} (chosen by FORESAY_BROWSER)`), text);
});

test("a Playwright that is installed and cannot be read still fails doctor", () => {
  const { code, text } = run({ playwright: "unreadable" });
  assert.equal(code, 1);
  assert.match(text, /^FAIL Playwright: @playwright\/test is installed here, but its browsers\.json could not be read\./m);
});

test("where nothing is given, doctor looks for Playwright itself: the repository has one, so it is reported", () => {
  const { text } = run({ playwright: undefined });
  assert.match(text, /^Playwright \d+\.\d+\.\d+$/m);
});

test("doctor says the tree comes through the DevTools port, and names no other source", () => {
  const { text } = run();
  assert.match(text, /^tree source: the DevTools port, on every platform and in whichever browser a launch gives$/m);
  assert.doesNotMatch(text, /extension|automatic pick|lower fidelity/i);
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

test("without a bundle doctor fails and says what to run, after saying what it knows of Playwright", () => {
  const { code, text } = run({ env: { ANNOUNCEMENT_EMULATOR_BUNDLE: join(tmpdir(), "no-such-bundle") } });
  assert.equal(code, 1);
  assert.match(text, /^Playwright 1\.63\.0$/m);
  assert.match(text, /npx foresay install/);
});

test("doctor starts the browser Playwright installed, and fails with the command that installs its libraries when it does not start", () => {
  assert.match(run().text, /^ok {3}chromium starts: Chromium 153\.0\.8010\.12$/m);
  const broken = run({ version: () => ({ status: 127, out: "error while loading shared libraries: libnss3.so" }) });
  assert.equal(broken.code, 1);
  assert.match(broken.text, /^FAIL chromium does not start: error while loading shared libraries: libnss3\.so\. On Linux, npx playwright install --with-deps chromium/m);
});

test("doctor does not start a browser that is not installed", () => {
  let started = 0;
  run({ playwright: pw({ fullInstalled: false }), version: () => { started += 1; return { status: 0, out: "" }; } });
  assert.equal(started, 0);
});
