import { spawn } from "node:child_process";
import { once } from "node:events";
import { existsSync, rmSync, statSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { dirname, join, resolve } from "node:path";

import { parseViewport } from "@a11ign/foresay/integration";

import { wrapperSource } from "../wrapper.ts";
import type { Command, ConfigFromResult, Run, ViewportFromResult } from "./commands.types.ts";

const CONFIGS = ["playwright.config.ts", "playwright.config.mts", "playwright.config.js", "playwright.config.mjs", "playwright.config.cjs"];

const NO_PLAYWRIGHT = `foresay: \`foresay test\` runs your Playwright tests, and @playwright/test is not installed here. Install it with \`npm i -D @playwright/test\` and \`npx playwright install chromium\`.
foresay: to read a page with no tests and no Playwright, run \`npx foresay open <address>\`.`;

/** `test` as the package `packageName` gives it: the wrapper config it writes imports from that name, which is the one the project installed. */
export const testCommandOf = (packageName: string): Command => ({
  name: "test",
  usage: `  test [--viewport <width>x<height>|none] [playwright test args]
                     run your Playwright tests with the middleware attached, without changing a file: it writes a wrapper config beside yours, runs \`playwright test\` with it, and removes it
                     --viewport sets the window a chromium project with no viewport of its own is laid out in (default: 1920x1009, the size the agreement figures are measured at; none keeps Playwright's)`,
  run: (commandLine) => runTests(commandLine, packageName),
});

async function runTests(commandLine: string[], packageName: string): Promise<number> {
  const { viewport, rest: withoutViewport } = viewportFrom(commandLine);
  const { named, rest } = configFrom(withoutViewport);
  refuseWithoutPlaywright(named);
  const path = configAt(named);
  const wrapper = join(dirname(path), `.foresay.config${path.endsWith(".ts") || path.endsWith(".mts") ? ".ts" : ".mjs"}`);
  writeFileSync(wrapper, wrapperSource(path, packageName, viewport === "none" ? null : viewport));
  return removingAfter(wrapper, () => playwrightTest(path, wrapper, rest));
}

/** The config file a `--config` `value` names, read as Playwright reads it: a file, or a directory that holds one. An empty value is the current directory. */
function configAt(value: string): string {
  const named = resolve(value);
  if (!statSync(named, { throwIfNoEntry: false })?.isDirectory()) return named;
  const found = CONFIGS.map((c) => join(named, c)).find(existsSync);
  if (!found) throw new Error(`foresay: no playwright.config.* ${value ? `in ${value}` : "here"}; pass --config <file>`);
  return found;
}

/** What named the run's config (empty for the current directory), and `commandLine` without that flag. `--config=<file>` is read as `--config <file>`: left in the arguments it would override the wrapper, and the run would have no predicted speech. */
function configFrom(commandLine: string[]): ConfigFromResult {
  const rest = commandLine.flatMap((argument) => (argument.startsWith("--config=") ? ["--config", argument.slice("--config=".length)] : argument));
  const at = rest.findIndex((argument) => argument === "-c" || argument === "--config");
  const value = at === -1 ? "" : (rest.splice(at, 2)[1] ?? "");
  return { named: value, rest };
}

/**
 * `--viewport <W>x<H>` (or `--viewport=<W>x<H>`) is taken out of `commandLine`, as `--config` is, because Playwright has no such flag.
 * A value that is not a size, or a flag with none, stops the run with the form to write.
 */
function viewportFrom(commandLine: string[]): ViewportFromResult {
  const rest = commandLine.flatMap((argument) => (argument.startsWith("--viewport=") ? ["--viewport", argument.slice("--viewport=".length)] : argument));
  const at = rest.indexOf("--viewport");
  if (at === -1) return { rest };
  const value = rest.splice(at, 2)[1] ?? "";
  return { viewport: value === "none" ? value : parseViewport(value), rest };
}

/** Runs the `playwright test` that the config at `path` resolves, with the `wrapper` config and the arguments left over, `rest`. */
async function playwrightTest(path: string, wrapper: string, rest: string[]): Promise<number> {
  const cli = createRequire(path).resolve("@playwright/test/cli");
  const child = spawn(process.execPath, [cli, "test", "--config", wrapper, ...rest], { stdio: "inherit", cwd: dirname(path) });
  const [code] = (await once(child, "exit")) as [number | null];
  return code ?? 1;
}

/** Stops a run whose config, `named` as `--config` gave it, is where no Playwright can be resolved, and says what to install. It is asked before the config is looked for: a folder without Playwright need have none. */
function refuseWithoutPlaywright(named: string): void {
  const at = resolve(named);
  const folder = statSync(at, { throwIfNoEntry: false })?.isDirectory() ? at : dirname(at);
  try { createRequire(join(folder, "noop.js")).resolve("@playwright/test/cli"); } catch { throw new Error(NO_PLAYWRIGHT); }
}

async function removingAfter(file: string, run: Run): Promise<number> {
  try { return await run(); } finally { rmSync(file, { force: true }); }
}

export const testCommand = testCommandOf("@a11ign/foresay-playwright");
