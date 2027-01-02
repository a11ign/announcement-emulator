import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { chmodSync, cpSync, mkdirSync, mkdtempSync, readFileSync, realpathSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

const CLI = fileURLToPath(new URL("cli.ts", import.meta.url));

test("`foresay install` says what it did and that it installs the runtime only, and exits 0", () => {
  const cache = mkdtempSync(join(tmpdir(), "ae-cli-cache-"));
  const installed = join(cache, `9.9.9-${process.platform}-${process.arch}`);
  mkdirSync(installed);
  writeFileSync(join(installed, "bundle.json"), "{}");
  const done = spawnSync(process.execPath, [pinnedCli(), "install"], { encoding: "utf8", env: { ...process.env, ANNOUNCEMENT_EMULATOR_PATH: cache } });
  assert.equal(done.status, 0, done.stderr);
  assert.match(done.stdout, /^foresay: already installed: .*\nforesay: that is the prediction runtime only: Foresay downloads no browser\./);
});

/** The command of a copy of the package that pins a runtime for this host, as a released one does and the repository does not. */
function pinnedCli(): string {
  const copy = mkdtempSync(join(tmpdir(), "ae-cli-pinned-"));
  cpSync(new URL(".", import.meta.url), join(copy, "src"), { recursive: true });
  writeFileSync(join(copy, "package.json"), JSON.stringify({ type: "module" }));
  writeFileSync(join(copy, "pins.json"), JSON.stringify({ version: "9.9.9", bundles: { [`${process.platform}-${process.arch}`]: { sha256: "0" } } }));
  return join(copy, "src", "cli.ts");
}

test("`foresay test` without the add-on says what to install and that `open` needs none, with or without a config", () => {
  for (const config of [false, true]) {
    const directory = folder();
    if (config) writeFileSync(join(directory, "playwright.config.ts"), "export default {};\n");
    const done = foresay(["test"], directory);
    assert.equal(done.status, 1, done.stdout);
    assert.match(done.stderr, /^foresay: .*@a11ign\/foresay-playwright is not installed here\. Install it with `npm i -D @a11ign\/foresay-playwright @playwright\/test`/m);
    assert.match(done.stderr, /npx foresay open <address>/);
  }
});

test("`foresay test` runs the add-on's `test` over the same arguments where the command is run, and exits with its code", () => {
  const directory = withAddOn('require("node:fs").writeFileSync("argv.json", JSON.stringify(process.argv.slice(2))); process.exit(3);\n');
  const done = foresay(["test", "--config=mine.config.ts", "--headed"], directory);
  assert.equal(done.status, 3, done.stderr);
  const ran = readFileSync(join(directory, "argv.json"), "utf8");
  assert.deepEqual(JSON.parse(ran), ["test", "--config=mine.config.ts", "--headed"]);
});

test("`foresay test` uses the add-on of the folder it is run in where the config's folder has none, and what it says is seen", () => {
  const project = withAddOn('console.log("said by the add-on");\n');
  const done = foresay(["test", "--config", join(folder(), "playwright.config.ts")], project);
  assert.equal(done.status, 0, done.stderr);
  assert.match(done.stdout, /^said by the add-on$/m);
});

test("`foresay test` uses the add-on installed beside the config it is given, from a folder above", () => {
  const project = withAddOn("process.exit(3);\n"), above = join(project, "..");
  for (const flag of [["--config", join(project, "playwright.config.ts")], [`--config=${project}`], ["-c", project]]) {
    const done = foresay(["test", ...flag], above);
    assert.equal(done.status, 3, done.stderr);
  }
});

test("`foresay doctor` fails on a missing browser with no add-on or no Playwright, and with both says so, passes and names the add-on's command", () => {
  const nowhere = folder();
  const environment = { ANNOUNCEMENT_EMULATOR_BUNDLE: startingBundle(), FORESAY_BROWSER: join(nowhere, "no-browser") };
  const alone = foresay(["doctor"], folder(), environment);
  assert.equal(alone.status, 1, alone.stdout);
  assert.match(alone.stdout, /^FAIL browser without Playwright: /m);
  assert.doesNotMatch(alone.stdout, /foresay-playwright/);
  const playwrightAlone = foresay(["doctor"], withPlaywright(folder()), environment);
  assert.equal(playwrightAlone.status, 1, playwrightAlone.stdout);
  const bare = foresay(["doctor"], withAddOn(""), environment);
  assert.equal(bare.status, 1, bare.stdout);
  const project = withPlaywright(withAddOn(""));
  const added = foresay(["doctor"], project, environment);
  assert.equal(added.status, 0, added.stdout);
  assert.match(added.stdout, /^browser without Playwright: /m);
  assert.match(added.stdout, /npx foresay-playwright doctor[^\n]*\n$/);
});

test("`foresay doctor` runs the checks and exits 1 when one fails", () => {
  const directory = folder();
  const done = foresay(["doctor"], directory, { ANNOUNCEMENT_EMULATOR_BUNDLE: join(directory, "none") });
  assert.equal(done.status, 1, done.stderr);
  assert.match(done.stdout, /^package /);
  assert.match(done.stdout, /^FAIL foresay: no runtime bundle /m);
});

/** A folder whose installed add-on has `script` for its command. */
function withAddOn(script: string): string {
  const directory = folder();
  const installed = join(directory, "node_modules", "@a11ign", "foresay-playwright");
  mkdirSync(installed, { recursive: true });
  writeFileSync(join(installed, "package.json"), JSON.stringify({ name: "@a11ign/foresay-playwright", exports: { "./package.json": "./package.json" }, bin: { "foresay-playwright": "./cli.js" } }));
  writeFileSync(join(installed, "cli.js"), script);
  return directory;
}

/** Puts a Playwright that resolves into `directory`, and gives it back. */
function withPlaywright(directory: string): string {
  const installed = join(directory, "node_modules", "@playwright", "test");
  mkdirSync(installed, { recursive: true });
  writeFileSync(join(installed, "cli.js"), "");
  return directory;
}

/** An empty folder, outside any project. */
function folder(): string {
  const made = mkdtempSync(join(tmpdir(), "ae-cli-"));
  return realpathSync(made);
}

/** A bundle whose Python starts, so that the browser is the one thing `doctor` can find wrong. */
function startingBundle(): string {
  const bundle = folder();
  writeFileSync(join(bundle, "bundle.json"), JSON.stringify({ nvda: { release: "r", commit: "c" }, chromiumTables: "1", python: "3", commit: "abc" }));
  mkdirSync(join(bundle, "python", "bin"), { recursive: true });
  const python = join(bundle, "python", "bin", "python3");
  writeFileSync(python, "#!/bin/sh\necho 3.13.16\n");
  chmodSync(python, 0o755);
  return bundle;
}

function foresay(commandLine: string[], cwd: string, environment: Record<string, string> = {}) {
  return spawnSync(process.execPath, [CLI, ...commandLine], { cwd, encoding: "utf8", env: { ...process.env, ...environment } });
}

test("the usage names the flag", () => {
  const done = spawnSync(process.execPath, [CLI], { encoding: "utf8" });
  assert.match(done.stdout, /--viewport <width>x<height>\|none/);
});

test("the usage, which holds the help of every command, does not call the capture machines the fleet", () => {
  const done = spawnSync(process.execPath, [CLI], { encoding: "utf8" });
  assert.match(done.stdout, /the size the agreement figures are measured at/);
  assert.doesNotMatch(done.stdout, /\bfleet/i);
});
