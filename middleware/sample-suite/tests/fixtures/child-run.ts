import { execFileSync } from "node:child_process";
import { mkdtempSync } from "node:fs";
import { createRequire } from "node:module";
import { tmpdir } from "node:os";
import { join } from "node:path";

import type { ChildOutput } from "./child-run.types.ts";

/** What `playwright test --config <config>` printed. */
export function runCheckConfig(config: string): string {
  // Playwright is found as this file would find it: a checkout has it above the suite, and a copy of the suite has it inside
  const cli = createRequire(import.meta.url).resolve("@playwright/test/cli");
  const commandLine = [cli, "test", "--config", config, "--reporter=line", `--output=${mkdtempSync(join(tmpdir(), "check-"))}`];
  try {
    return execFileSync(process.execPath, commandLine, { encoding: "utf8", env: childEnvironment() });
  } catch (error) {
    const { stdout = "", stderr = "" } = error as ChildOutput;
    throw new Error(`the child run failed:\n${stdout}\n${stderr}`, { cause: error });
  }
}

/**
 * A child run of Playwright under the corpus project itself (a `*.check.config.ts`), with an output folder of its own (the outer run's results are not cleared by it), so that a project whose `use` Playwright did not apply fails.
 * The outer run is a Foresay run: what attaches Foresay to it is left behind, so the child is a plain Playwright run of the project. It gets the few variables a browser needs, and nothing of the worker's.
 */
function childEnvironment(): NodeJS.ProcessEnv {
  const keep = ["PATH", "HOME", "USER", "TMPDIR", "LANG", "DISPLAY", "XDG_CACHE_HOME", "XDG_RUNTIME_DIR", "PLAYWRIGHT_BROWSERS_PATH"];
  return Object.fromEntries(keep.flatMap((key) => (process.env[key] === undefined ? [] : [[key, process.env[key]]])));
}
