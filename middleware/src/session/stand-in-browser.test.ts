import assert from "node:assert/strict";
import { type ChildProcess, spawn } from "node:child_process";
import { once } from "node:events";
import { linkSync, mkdtempSync, readFileSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import type { Readable, Writable } from "node:stream";
import { test } from "node:test";

import type { StandInBrowser } from "./stand-ins.types.ts";

test("what the stand-in browser was asked is replaced as a whole, never rewritten where a test reads it", async () => {
  const given = standInBrowser();
  try {
    assert.deepEqual(await askedTwice(given), [1, 2]);
  } finally {
    given.browser.kill("SIGKILL");
  }
});

/** The stand-in browser, run on the pipe a session gives it, in a new folder of its own. */
function standInBrowser(): StandInBrowser {
  const folder = mkdtempSync(join(tmpdir(), "ae-stand-in-"));
  writeFileSync(join(folder, "behaviour.json"), "{}");
  const loader = join(folder, "chromium.mjs");
  writeFileSync(loader, `import(${JSON.stringify(new URL("stand-in-browser.mjs", import.meta.url).href)});\n`);
  return { folder, browser: spawn(process.execPath, [loader], { stdio: ["ignore", "ignore", "inherit", "pipe", "pipe"] }) };
}

/**
 * What a second name of `asked.json`, made between two commands, and the file itself, in the `folder` of the running `browser`, hold after them: the first keeps what it had only where the file is replaced.
 * Rewritten in place, it was read empty by a test while the browser still answered, which failed CI with "Unexpected end of JSON input".
 */
async function askedTwice({ folder, browser }: StandInBrowser): Promise<number[]> {
  const asked = join(folder, "asked.json"), before = join(folder, "before.json");
  await ask(browser, 1);
  linkSync(asked, before);
  await ask(browser, 2);
  return [countIn(before), countIn(asked)];
}

/** Sends `browser` a command numbered `id`, and waits for its answer. */
async function ask(browser: ChildProcess, id: number): Promise<void> {
  const answered = once(browser.stdio[4] as Readable, "data");
  (browser.stdio[3] as Writable).write(`${JSON.stringify({ id, method: "Browser.getVersion" })}\0`);
  await answered;
}

const countIn = (path: string): number => (JSON.parse(readFileSync(path, "utf8")) as unknown[]).length;
