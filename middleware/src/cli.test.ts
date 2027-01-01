import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { cpSync, existsSync, mkdirSync, mkdtempSync, readFileSync, realpathSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import type { WrapperForResult } from "./cli.types.ts";

const CLI = fileURLToPath(new URL("cli.ts", import.meta.url));

test("`foresay test` runs playwright with the wrapper of the config named, however the flag is spelled, and hands the other arguments on", () => {
  for (const commandLine of [["--config", "mine.config.ts"], ["-c", "mine.config.ts"], ["--config=mine.config.ts"]]) {
    assert.deepEqual(handedOn([...commandLine, "--headed"]), ["test", "--config", ".foresay.config.ts", "--headed"], commandLine.join(" "));
  }
});

test("a `--config` that names a directory runs the config in it, and says so where there is none", () => {
  for (const commandLine of [["--config=e2e"], ["-c", "e2e"]]) {
    const directory = project();
    mkdirSync(join(directory, "e2e"));
    writeFileSync(join(directory, "e2e", "playwright.config.ts"), "export default {};\n");
    assert.deepEqual(handedOn(commandLine, directory, "e2e"), ["test", "--config", "e2e/.foresay.config.ts"], commandLine.join(" "));
  }
  const bare = project();
  mkdirSync(join(bare, "e2e"));
  const done = spawnSync(process.execPath, [CLI, "test", "--config=e2e"], { cwd: bare, encoding: "utf8" });
  assert.equal(done.status, 1);
  assert.match(done.stderr, /^foresay: no playwright\.config\.\* in e2e; pass --config <file>$/m);
});

test("an empty `--config=`, as an unset variable leaves it, runs the config here", () => {
  const directory = project();
  writeFileSync(join(directory, "playwright.config.ts"), "export default {};\n");
  assert.deepEqual(handedOn(["--config=", "--headed"], directory), ["test", "--config", ".foresay.config.ts", "--headed"]);
});

test("`foresay test` where no Playwright resolves says what to install, with no config, with a config here, with a directory named and with a file that is not there", () => {
  for (const said of [bare([]), bare([], { config: true }), bare(["--config=e2e"]), bare(["-c", "missing.config.ts"])]) {
    assert.match(said, /^foresay: .*@playwright\/test is not installed here\. Install it with `npm i -D @playwright\/test` and `npx playwright install chromium`\.$/m);
    assert.match(said, /npx foresay open <address>/);
  }
});

/** What `foresay test` with `commandLine` says in a folder that has no Playwright, with a config of its own where `config` says so. It must fail and leave no wrapper config. */
function bare(commandLine: string[], { config = false } = {}): string {
  const directory = bareFolder();
  if (config) writeFileSync(join(directory, "playwright.config.ts"), "export default {};\n");
  const done = spawnSync(process.execPath, [CLI, "test", ...commandLine], { cwd: directory, encoding: "utf8" });
  assert.equal(done.status, 1, done.stdout);
  assert.equal(existsSync(join(directory, ".foresay.config.ts")), false, "a wrapper config was left");
  return done.stderr;
}

/** A folder with an empty `e2e` and no Playwright. */
function bareFolder(): string {
  const made = mkdtempSync(join(tmpdir(), "ae-cli-bare-"));
  const directory = realpathSync(made);
  mkdirSync(join(directory, "e2e"));
  return directory;
}

/** The wrapper config `foresay test <args>` writes, read while `playwright` runs: the fake `playwright` copies it before the CLI removes it. */
function wrapperFor(commandLine: string[]): WrapperForResult {
  const directory = project();
  writeFileSync(join(directory, "node_modules", "@playwright", "test", "cli.js"), 'const fs = require("node:fs"); fs.writeFileSync("argv.json", JSON.stringify(process.argv.slice(2))); fs.copyFileSync(process.argv[process.argv.indexOf("--config") + 1], "wrapper.txt");\n');
  const argv = handedOn(["--config", "mine.config.ts", ...commandLine], directory);
  return { argv, wrapper: readFileSync(join(directory, "wrapper.txt"), "utf8") };
}

/** A project whose `@playwright/test/cli` only writes down the arguments it was run with. */
function project(): string {
  const directory = realpathSync(mkdtempSync(join(tmpdir(), "ae-cli-")));
  const playwright = join(directory, "node_modules", "@playwright", "test");
  mkdirSync(playwright, { recursive: true });
  writeFileSync(join(playwright, "package.json"), JSON.stringify({ name: "@playwright/test", exports: { "./cli": "./cli.js" } }));
  writeFileSync(join(playwright, "cli.js"), 'require("node:fs").writeFileSync("argv.json", JSON.stringify(process.argv.slice(2)));\n');
  writeFileSync(join(directory, "mine.config.ts"), "export default {};\n");
  return directory;
}

/** What `foresay test <args>` hands to `playwright`, which it runs in the directory of the config, `ranIn`. */
function handedOn(commandLine: string[], directory = project(), ranIn = "."): string[] {
  const done = spawnSync(process.execPath, [CLI, "test", ...commandLine], { cwd: directory, encoding: "utf8" });
  assert.equal(done.status, 0, done.stderr);
  const argv = JSON.parse(readFileSync(join(directory, ranIn, "argv.json"), "utf8")) as string[];
  return argv.map((a) => a.replace(`${directory}/`, ""));
}

test("a `-c` with nothing after it runs the config here, as an empty `--config=` does", () => {
  const directory = project();
  writeFileSync(join(directory, "playwright.config.ts"), "export default {};\n");
  assert.deepEqual(handedOn(["-c"], directory), ["test", "--config", ".foresay.config.ts"]);
});

test("`--viewport` is taken out of the arguments, in either spelling, and written into the wrapper", () => {
  for (const commandLine of [["--viewport", "1280x720"], ["--viewport=1280x720"]]) {
    const { argv, wrapper } = wrapperFor([...commandLine, "--headed"]);
    assert.deepEqual(argv, ["test", "--config", ".foresay.config.ts", "--headed"], commandLine.join(" "));
    assert.match(wrapper, /withAnnouncements\(config, \{ viewport: \{"width":1280,"height":720\} \}\)/, commandLine.join(" "));
  }
});

test("`--viewport none` leaves Playwright's own window size, and no flag leaves the wrapper as it was", () => {
  assert.match(wrapperFor(["--viewport", "none"]).wrapper, /withAnnouncements\(config, \{ viewport: null \}\)/);
  assert.match(wrapperFor(["--headed"]).wrapper, /withAnnouncements\(config\);\n$/);
});

test("a `--viewport` that is not a size stops the run and says what to write, and nothing is run", () => {
  for (const commandLine of [["--viewport", "wide"], ["--viewport=1920"], ["--viewport"], ["--viewport", "--headed"]]) {
    const directory = project();
    const done = spawnSync(process.execPath, [CLI, "test", "--config", "mine.config.ts", ...commandLine], { cwd: directory, encoding: "utf8" });
    assert.equal(done.status, 1, commandLine.join(" "));
    assert.match(done.stderr, /is not a window size: write it as <width>x<height>/, commandLine.join(" "));
    assert.equal(existsSync(join(directory, "argv.json")), false, "playwright was not run");
  }
});

test("`foresay test` exits with the code of the run", () => {
  const directory = project();
  writeFileSync(join(directory, "node_modules", "@playwright", "test", "cli.js"), "process.exit(3);\n");
  assert.equal(foresay(["test", "--config", "mine.config.ts"], directory).status, 3);
});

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

test("`foresay doctor` runs the checks and exits 1 when one fails", () => {
  const directory = project();
  const done = foresay(["doctor"], directory, { ANNOUNCEMENT_EMULATOR_BUNDLE: join(directory, "none") });
  assert.equal(done.status, 1, done.stderr);
  assert.match(done.stdout, /^package /);
  assert.match(done.stdout, /^FAIL foresay: no runtime bundle /m);
});

function foresay(commandLine: string[], cwd: string, environment: Record<string, string> = {}) {
  return spawnSync(process.execPath, [CLI, ...commandLine], { cwd, encoding: "utf8", env: { ...process.env, ...environment } });
}

test("the usage names the flag", () => {
  const done = spawnSync(process.execPath, [CLI], { encoding: "utf8" });
  assert.match(done.stdout, /--viewport <width>x<height>\|none/);
});
