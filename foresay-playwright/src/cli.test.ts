import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, realpathSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";
import { fileURLToPath } from "node:url";

import type { WrapperForResult } from "./cli.types.ts";

const CLI = fileURLToPath(new URL("cli.ts", import.meta.url));
/** The add-on's command with plain Node, where Foresay is read from its source. */
const RUN = ["--import", new URL("../../middleware/test-setup/core-from-source.mjs", import.meta.url).href, CLI];

test("`test` runs playwright with the wrapper of the config named, however the flag is spelled, and hands the other arguments on", () => {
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
  const done = spawnSync(process.execPath, [...RUN, "test", "--config=e2e"], { cwd: bare, encoding: "utf8" });
  assert.equal(done.status, 1);
  assert.match(done.stderr, /^foresay: no playwright\.config\.\* in e2e; pass --config <file>$/m);
});

test("an empty `--config=`, as an unset variable leaves it, runs the config here", () => {
  const directory = project();
  writeFileSync(join(directory, "playwright.config.ts"), "export default {};\n");
  assert.deepEqual(handedOn(["--config=", "--headed"], directory), ["test", "--config", ".foresay.config.ts", "--headed"]);
});

test("`test` where no Playwright resolves says what to install, with no config, with a config here, with a directory named and with a file that is not there", () => {
  for (const said of [bare([]), bare([], { config: true }), bare(["--config=e2e"]), bare(["-c", "missing.config.ts"])]) {
    assert.match(said, /^foresay: .*@playwright\/test is not installed here\. Install it with `npm i -D @playwright\/test` and `npx playwright install chromium`\.$/m);
    assert.match(said, /npx foresay open <address>/);
  }
});

/** What `test` with `commandLine` says in a folder that has no Playwright, with a config of its own where `config` says so. It must fail and leave no wrapper config. */
function bare(commandLine: string[], { config = false } = {}): string {
  const directory = bareFolder();
  if (config) writeFileSync(join(directory, "playwright.config.ts"), "export default {};\n");
  const done = spawnSync(process.execPath, [...RUN, "test", ...commandLine], { cwd: directory, encoding: "utf8" });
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
  const done = spawnSync(process.execPath, [...RUN, "test", ...commandLine], { cwd: directory, encoding: "utf8" });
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
    const done = spawnSync(process.execPath, [...RUN, "test", "--config", "mine.config.ts", ...commandLine], { cwd: directory, encoding: "utf8" });
    assert.equal(done.status, 1, commandLine.join(" "));
    assert.match(done.stderr, /is not a window size: write it as <width>x<height>/, commandLine.join(" "));
    assert.equal(existsSync(join(directory, "argv.json")), false, "playwright was not run");
  }
});

test("the command alone prints the usage and exits 0, and an unknown one exits 1", () => {
  const alone = foresay([], project()), unknown = foresay(["tset"], project());
  assert.deepEqual([alone.status, unknown.status], [0, 1]);
  assert.match(unknown.stdout, /^foresay-playwright <command>$/m);
});

test("a `.mts` config gets a TypeScript wrapper", () => {
  const directory = project();
  writeFileSync(join(directory, "playwright.config.mts"), "export default {};\n");
  assert.deepEqual(handedOn(["--config", "playwright.config.mts"], directory), ["test", "--config", ".foresay.config.ts"]);
});

test("a `--config` that names no file is handed to Playwright, which says so, and stops nothing here", () => {
  assert.deepEqual(handedOn(["--config", "missing.config.ts"]), ["test", "--config", ".foresay.config.ts"]);
});

test("`test` exits with the code of the run", () => {
  const directory = project();
  writeFileSync(join(directory, "node_modules", "@playwright", "test", "cli.js"), "process.exit(3);\n");
  assert.equal(foresay(["test", "--config", "mine.config.ts"], directory).status, 3);
});

function foresay(commandLine: string[], cwd: string) {
  return spawnSync(process.execPath, [...RUN, ...commandLine], { cwd, encoding: "utf8" });
}

test("the usage names the flag", () => {
  const done = spawnSync(process.execPath, RUN, { encoding: "utf8" });
  assert.match(done.stdout, /--viewport <width>x<height>\|none/);
});

test("the usage does not call the capture machines the fleet", () => {
  const done = spawnSync(process.execPath, RUN, { encoding: "utf8" });
  assert.match(done.stdout, /the size the agreement figures are measured at/);
  assert.doesNotMatch(done.stdout, /\bfleet/i);
});

test("the wrapper the command writes imports from the add-on, which is the package the project installed", () => {
  assert.match(wrapperFor([]).wrapper, /^import \{ withAnnouncements \} from "@a11ign\/foresay-playwright";$/m);
});
