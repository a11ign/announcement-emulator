// A11-279: the middleware tests make about 15,000 folders in /tmp (`ae-*`) and never remove them. On 2026-10-25 a host with /tmp at
// 19,960 entries stalled in an ext4 directory read for 26 s and rebooted, killing every run on it. This is rstest's globalSetup: it
// makes ONE private directory for the whole run, points TMPDIR at it before the workers fork (rstest hands a globalSetup's
// environment changes to every worker), and removes it when the run ends. Every `tmpdir()` in the tests then lands inside it, so no
// test is edited and /tmp gains nothing.
import { mkdirSync, mkdtempSync, rmSync } from "node:fs";
import { homedir } from "node:os";
import { basename, join, resolve } from "node:path";

export const RUN_PREFIX = "ae-run-";

let made = null;

export function setup() {
  made = makeRunTemporary();
  process.env.TMPDIR = made;
}

/**
 * Makes `<base>/ae-run-XXXXXX` and returns its path. The name is kept short on purpose: Chromium puts a socket under `$TMPDIR` and refuses
 * a path over 107 characters (measured: a TMPDIR of 63 characters or more kills Playwright's Chromium at launch), and mkdtemp makes the name unique per run.
 */
export function makeRunTemporary(environment = process.env) {
  const base = privateBase(environment);
  mkdirSync(base, { recursive: true });
  return mkdtempSync(join(base, RUN_PREFIX));
}

/**
 * Where a run's directory is made: A11Y_PRIVATE_TMP_BASE when set, else `~/.cache/a11ign/tmp` (agent-org's default too). NOT a folder inside
 * this package: `readPlaywright` and the bundle lookups resolve upward from a test's temp directory, so under `middleware/` they would find
 * this package's own `node_modules` and the "no Playwright here" tests (playwright-chromium.test.ts) would read a Playwright that is not theirs.
 */
export function privateBase(environment = process.env) {
  return environment.A11Y_PRIVATE_TMP_BASE ? resolve(environment.A11Y_PRIVATE_TMP_BASE) : join(homedir(), ".cache", "a11ign", "tmp");
}

export function teardown() {
  if (made) removeRunTemporary(made);
  made = null;
}

/** Removes a directory `makeRunTemporary` made, and nothing else: a path not named `ae-run-*` is refused. */
export function removeRunTemporary(dir) {
  if (!basename(dir).startsWith(RUN_PREFIX)) throw new Error(`refusing to remove ${dir}: not an ${RUN_PREFIX}* directory`);
  rmSync(dir, { recursive: true, force: true });
}
