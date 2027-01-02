import assert from "node:assert/strict";
import { spawnSync } from "node:child_process";
import { test } from "node:test";

const FROM_SOURCE = new URL("../../middleware/test-setup/core-from-source.mjs", import.meta.url).href;

/** The modules Node has loaded for its HTTP clients once `entry`, a module beside this one, is imported. */
function httpLoadedBy(entry: string): string {
  const program = `await import(${JSON.stringify(new URL(entry, import.meta.url).href)}); console.log(process.moduleLoadList.filter((name) => / https?$/.test(name)).join());`;
  const done = spawnSync(process.execPath, ["--import", FROM_SOURCE, "--input-type=module", "-e", program], { encoding: "utf8" });
  assert.equal(done.status, 0, done.stderr);
  return done.stdout.trim();
}

for (const entry of ["index.ts", "reporter.ts"]) {
  test(`importing the add-on's ${entry}, as every worker of a run does, loads no HTTP client: only a download needs one`, () => {
    assert.equal(httpLoadedBy(entry), "");
  });
}
