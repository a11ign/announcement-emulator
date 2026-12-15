import { test } from "node:test";
import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { mkdirSync, mkdtempSync, readFileSync, realpathSync, writeFileSync } from "node:fs";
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

/** What `foresay test <args>` hands to `playwright`. */
function handedOn(args: string[]): string[] {
  const dir = project();
  const done = spawnSync(process.execPath, [CLI, "test", ...args], { cwd: dir, encoding: "utf8" });
  assert.equal(done.status, 0, done.stderr);
  const argv = JSON.parse(readFileSync(join(dir, "argv.json"), "utf8")) as string[];
  return argv.map((a) => a.replace(`${dir}/`, ""));
}

test("`foresay test` runs playwright with the wrapper of the config named, however the flag is spelled, and hands the other arguments on", () => {
  for (const args of [["--config", "mine.config.ts"], ["-c", "mine.config.ts"], ["--config=mine.config.ts"]]) {
    assert.deepEqual(handedOn([...args, "--headed"]), ["test", "--config", ".foresay.config.ts", "--headed"], args.join(" "));
  }
});
