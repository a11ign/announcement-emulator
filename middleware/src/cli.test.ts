import { test } from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { existsSync, mkdirSync, mkdtempSync, readFileSync, realpathSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { fileURLToPath } from "node:url";

const CLI = fileURLToPath(new URL("cli.ts", import.meta.url));

/** A project whose `@playwright/test/cli` only writes down the arguments it was run with. */
function project(): string {
  const dir = realpathSync(mkdtempSync(join(tmpdir(), "ae-cli-")));
  const playwright = join(dir, "node_modules", "@playwright", "test");
  mkdirSync(playwright, { recursive: true });
  writeFileSync(join(playwright, "package.json"), JSON.stringify({ name: "@playwright/test", exports: { "./cli": "./cli.js" } }));
  writeFileSync(join(playwright, "cli.js"), 'require("node:fs").writeFileSync("argv.json", JSON.stringify(process.argv.slice(2)));\n');
  writeFileSync(join(dir, "mine.config.ts"), "export default {};\n");
  return dir;
}

/** What `foresay test <args>` hands to `playwright`, which it runs in the directory of the config, `ranIn`. */
function handedOn(args: string[], dir = project(), ranIn = "."): string[] {
  const done = spawnSync(process.execPath, [CLI, "test", ...args], { cwd: dir, encoding: "utf8" });
  assert.equal(done.status, 0, done.stderr);
  const argv = JSON.parse(readFileSync(join(dir, ranIn, "argv.json"), "utf8")) as string[];
  return argv.map((a) => a.replace(`${dir}/`, ""));
}

test("`foresay test` runs playwright with the wrapper of the config named, however the flag is spelled, and hands the other arguments on", () => {
  for (const args of [["--config", "mine.config.ts"], ["-c", "mine.config.ts"], ["--config=mine.config.ts"]]) {
    assert.deepEqual(handedOn([...args, "--headed"]), ["test", "--config", ".foresay.config.ts", "--headed"], args.join(" "));
  }
});

test("a `--config` that names a directory runs the config in it, and says so where there is none", () => {
  for (const args of [["--config=e2e"], ["-c", "e2e"]]) {
    const dir = project();
    mkdirSync(join(dir, "e2e"));
    writeFileSync(join(dir, "e2e", "playwright.config.ts"), "export default {};\n");
    assert.deepEqual(handedOn(args, dir, "e2e"), ["test", "--config", "e2e/.foresay.config.ts"], args.join(" "));
  }
  const bare = project();
  mkdirSync(join(bare, "e2e"));
  const done = spawnSync(process.execPath, [CLI, "test", "--config=e2e"], { cwd: bare, encoding: "utf8" });
  assert.equal(done.status, 1);
  assert.match(done.stderr, /^foresay: no playwright\.config\.\* in e2e; pass --config <file>$/m);
});

test("an empty `--config=`, as an unset variable leaves it, runs the config here", () => {
  const dir = project();
  writeFileSync(join(dir, "playwright.config.ts"), "export default {};\n");
  assert.deepEqual(handedOn(["--config=", "--headed"], dir), ["test", "--config", ".foresay.config.ts", "--headed"]);
});

/** The wrapper config `foresay test <args>` writes, read while `playwright` runs: the fake `playwright` copies it before the CLI removes it. */
function wrapperFor(args: string[]): { argv: string[]; wrapper: string } {
  const dir = project();
  writeFileSync(join(dir, "node_modules", "@playwright", "test", "cli.js"), 'const fs = require("node:fs"); fs.writeFileSync("argv.json", JSON.stringify(process.argv.slice(2))); fs.copyFileSync(process.argv[process.argv.indexOf("--config") + 1], "wrapper.txt");\n');
  const argv = handedOn(["--config", "mine.config.ts", ...args], dir);
  return { argv, wrapper: readFileSync(join(dir, "wrapper.txt"), "utf8") };
}

test("`--viewport` is taken out of the arguments, in either spelling, and written into the wrapper", () => {
  for (const args of [["--viewport", "1280x720"], ["--viewport=1280x720"]]) {
    const { argv, wrapper } = wrapperFor([...args, "--headed"]);
    assert.deepEqual(argv, ["test", "--config", ".foresay.config.ts", "--headed"], args.join(" "));
    assert.match(wrapper, /withAnnouncements\(config, \{ viewport: \{"width":1280,"height":720\} \}\)/, args.join(" "));
  }
});

test("`--viewport none` leaves Playwright's own window size, and no flag leaves the wrapper as it was", () => {
  assert.match(wrapperFor(["--viewport", "none"]).wrapper, /withAnnouncements\(config, \{ viewport: null \}\)/);
  assert.match(wrapperFor(["--headed"]).wrapper, /withAnnouncements\(config\);\n$/);
});

test("a `--viewport` that is not a size stops the run and says what to write, and nothing is run", () => {
  for (const args of [["--viewport", "wide"], ["--viewport=1920"], ["--viewport"], ["--viewport", "--headed"]]) {
    const dir = project();
    const done = spawnSync(process.execPath, [CLI, "test", "--config", "mine.config.ts", ...args], { cwd: dir, encoding: "utf8" });
    assert.equal(done.status, 1, args.join(" "));
    assert.match(done.stderr, /is not a window size: write it as <width>x<height>/, args.join(" "));
    assert.equal(existsSync(join(dir, "argv.json")), false, "playwright was not run");
  }
});

test("the usage names the flag", () => {
  const done = spawnSync(process.execPath, [CLI], { encoding: "utf8" });
  assert.match(done.stdout, /--viewport <width>x<height>\|none/);
});
