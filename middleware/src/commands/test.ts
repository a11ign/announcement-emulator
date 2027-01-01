import { spawn } from "node:child_process";
import { once } from "node:events";
import { existsSync, rmSync, statSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { dirname, join, resolve } from "node:path";

import { parseViewport } from "../integration.ts";
import { wrapperSource } from "../wrapper.ts";
import type { Command, ConfigFromResult, Run, ViewportFromResult } from "./commands.types.ts";

const CONFIGS = ["playwright.config.ts", "playwright.config.mts", "playwright.config.js", "playwright.config.mjs", "playwright.config.cjs"];

async function runTests(commandLine: string[]): Promise<number> {
  const { viewport, rest: withoutViewport } = viewportFrom(commandLine);
  const { path, rest } = configFrom(withoutViewport);
  const wrapper = join(dirname(path), `.foresay.config${path.endsWith(".ts") || path.endsWith(".mts") ? ".ts" : ".mjs"}`);
  writeFileSync(wrapper, wrapperSource(path, "@a11ign/foresay", viewport === "none" ? null : viewport));
  return removingAfter(wrapper, () => playwrightTest(path, wrapper, rest));
}

async function removingAfter(file: string, run: Run): Promise<number> {
  try { return await run(); } finally { rmSync(file, { force: true }); }
}

/** Runs the `playwright test` that the config at `path` resolves, with the `wrapper` config and the arguments left over, `rest`. */
async function playwrightTest(path: string, wrapper: string, rest: string[]): Promise<number> {
  const cli = createRequire(path).resolve("@playwright/test/cli");
  const child = spawn(process.execPath, [cli, "test", "--config", wrapper, ...rest], { stdio: "inherit", cwd: dirname(path) });
  const [code] = (await once(child, "exit")) as [number | null];
  return code ?? 1;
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

/** The config the run uses, and `commandLine` without the flag that named it. `--config=<file>` is read as `--config <file>`: left in the arguments it would override the wrapper, and the run would have no predicted speech. */
function configFrom(commandLine: string[]): ConfigFromResult {
  const rest = commandLine.flatMap((argument) => (argument.startsWith("--config=") ? ["--config", argument.slice("--config=".length)] : argument));
  const at = rest.findIndex((argument) => argument === "-c" || argument === "--config");
  const value = at === -1 ? "" : (rest.splice(at, 2)[1] ?? "");
  return { path: configAt(value), rest };
}

/** The config file a `--config` `value` names, read as Playwright reads it: a file, or a directory that holds one. An empty value is the current directory. */
function configAt(value: string): string {
  const named = resolve(value);
  if (!statSync(named, { throwIfNoEntry: false })?.isDirectory()) return named;
  const found = CONFIGS.map((c) => join(named, c)).find(existsSync);
  if (!found) throw new Error(`foresay: no playwright.config.* ${value ? `in ${value}` : "here"}; pass --config <file>`);
  return found;
}

export const testCommand: Command = {
  name: "test",
  usage: `  test [--viewport <width>x<height>|none] [playwright test args]
                     run your Playwright tests with the middleware attached, without changing a file: it writes a wrapper config beside yours, runs \`playwright test\` with it, and removes it
                     --viewport sets the window a chromium project with no viewport of its own is laid out in (default: the fleet's, 1920x1009; none keeps Playwright's)`,
  run: runTests,
};
