import assert from "node:assert/strict";
import { chmodSync, mkdirSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";

import { Runtime } from "./runtime.ts";

async function started(options: ConstructorParameters<typeof Runtime>[2] = {}) {
  const { bundle, args } = bundleThatWritesItsArguments();
  const runtime = new Runtime(bundle, { mark: "a-mark", profiles: "/the/profiles" }, options);
  await runtime.ready;
  await runtime.stop();
  return args();
}

/** A bundle whose Python is a script that writes the command line it was started with, says the runtime is ready, and waits for the quit. */
function bundleThatWritesItsArguments() {
  const bundle = mkdtempSync(join(tmpdir(), "ae-runtime-"));
  mkdirSync(join(bundle, "python", "bin"), { recursive: true });
  const python = join(bundle, "python", "bin", "python3");
  writeFileSync(python, `#!/bin/sh\necho "$@" > "$0.args"\necho '{"type":"ready","bootMs":1}'\nread line\n`);
  chmodSync(python, 0o755);
  return { bundle, args: () => readFileSync(`${python}.args`, "utf8").trim().split(" ") };
}

test("the runtime is told to check each incremental read of the tree against a read from scratch only when the config asks for it (A11-229)", async () => {
  assert.ok((await started({ verify: true })).includes("--verify"));
  assert.ok(!(await started()).includes("--verify"));
  assert.ok(!(await started({ verify: false })).includes("--verify"));
});

test("the runtime is told the mark of its browser and where the profiles are, and is given no port and no tree source (A11-945)", async () => {
  const commandLine = await started();
  assert.deepEqual(commandLine.slice(commandLine.indexOf("--browser-mark"), commandLine.indexOf("--browser-mark") + 4), ["--browser-mark", "a-mark", "--profiles", "/the/profiles"]);
  for (const flag of ["--port", "--cdp", "--tree", "--fallback-after"]) assert.ok(!commandLine.includes(flag), flag);
});

/** A bundle whose runtime says it is ready, and then does `script` with what it is told. */
async function runtimeThat(script: string) {
  const bundle = mkdtempSync(join(tmpdir(), "ae-runtime-"));
  mkdirSync(join(bundle, "python", "bin"), { recursive: true });
  const python = join(bundle, "python", "bin", "python3");
  writeFileSync(python, `#!/bin/sh\necho '{"type":"ready","bootMs":1}'\n${script}\n`);
  chmodSync(python, 0o755);
  const runtime = new Runtime(bundle, { mark: "a-mark", profiles: "/the/profiles" });
  await runtime.ready;
  return runtime;
}

const NOTHING = { snapshots: 0, speechMs: 0, sweepMs: [], keys: 0, skippedSweeps: 0, lostSnapshots: 0, lostEvents: 0 };

test("a drain of a runtime that dies before it answers is over, and says why (A11-591)", { timeout: 20_000 }, async () => {
  for (const [script, why] of [["read line; exit 3", "the runtime exited 3"], ["read line; exit 0", "the runtime exited 0"], ["read line; kill -9 $$", "the runtime exited SIGKILL"]] as const) {
    const runtime = await runtimeThat(script);
    assert.deepEqual(await runtime.drain(), NOTHING);
    assert.equal(runtime.failure, why);
    await runtime.stop();
  }
});

test("a runtime that died during the run is not one that drained nothing, and one that quit when told did not fail", { timeout: 20_000 }, async () => {
  const died = await runtimeThat("exit 2");
  while (!died.failure) await new Promise((r) => setTimeout(r, 10));
  assert.deepEqual(await died.drain(), NOTHING);
  assert.equal(died.failure, "the runtime exited 2");

  const fine = await runtimeThat(`read line; echo '{"type":"drained","id":1,"stats":{"lostEvents":4}}'; read line`);
  assert.equal((await fine.drain()).lostEvents, 4);
  await fine.stop();
  assert.equal(fine.failure, null);
});

test("the runtime is told to follow NVDA's focus only when the config asks for it (A11-1084)", async () => {
  assert.ok((await started({ followNvdaFocus: true })).includes("--follow-nvda-focus"));
  assert.ok(!(await started()).includes("--follow-nvda-focus"));
  assert.ok(!(await started({ followNvdaFocus: false })).includes("--follow-nvda-focus"));
});

test("the runtime is told it may scroll as NVDA does only when the config asks for it (A11-1127)", async () => {
  assert.ok((await started({ scrollAsNvda: true })).includes("--scroll-as-nvda"));
  assert.ok(!(await started()).includes("--scroll-as-nvda"));
  assert.ok(!(await started({ scrollAsNvda: false })).includes("--scroll-as-nvda"));
});
