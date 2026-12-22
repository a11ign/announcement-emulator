import { execFileSync } from "node:child_process";
import { mkdtempSync } from "node:fs";
import { createRequire } from "node:module";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test, expect } from "@playwright/test";

// The window a corpus page with no recorded size is read at (A11-764): every record of the fleet at 1920x1080 says innerWidth 1904 x innerHeight 1041.
// A child run, with an output folder of its own (the outer run's results are not cleared by it), of Playwright under the corpus project itself (window.check.config.ts, tests/window) reports the window its page is in, so a project whose `use.viewport` Playwright did not apply fails here.
// The outer run is a Foresay run: what attaches Foresay to it is left behind, so the child is a plain Playwright run of the project. It gets the few variables a browser needs, and nothing of the worker's.
function childEnv(): NodeJS.ProcessEnv {
  const keep = ["PATH", "HOME", "USER", "TMPDIR", "LANG", "DISPLAY", "XDG_CACHE_HOME", "XDG_RUNTIME_DIR", "PLAYWRIGHT_BROWSERS_PATH"];
  return Object.fromEntries(keep.flatMap((key) => (process.env[key] === undefined ? [] : [[key, process.env[key]]])));
}

function runChild(args: string[]): string {
  try {
    return execFileSync(process.execPath, args, { encoding: "utf8", env: childEnv() });
  } catch (error) {
    const { stdout, stderr } = error as { stdout?: string; stderr?: string };
    throw new Error(`the child run failed:\n${stdout ?? ""}\n${stderr ?? ""}`, { cause: error });
  }
}

test("a page under the corpus project is in the fleet's window, innerWidth 1904 x innerHeight 1041", async () => {
  // Playwright is found as this file would find it: a checkout has it above the suite, and a copy of the suite has it inside
  const cli = createRequire(import.meta.url).resolve("@playwright/test/cli");
  const args = [cli, "test", "--config", "window.check.config.ts", "--reporter=line", `--output=${mkdtempSync(join(tmpdir(), "window-check-"))}`];
  const output = runChild(args);
  expect(output).toContain("1 passed");
});
