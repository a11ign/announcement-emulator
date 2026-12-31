#!/usr/bin/env node
import { spawn } from "node:child_process";
import { existsSync, rmSync, statSync, writeFileSync } from "node:fs";
import { createRequire } from "node:module";
import { dirname, join, resolve } from "node:path";

import type { ConfigFromResult, ViewportFromResult } from "./cli.types.ts";
import { doctor } from "./doctor.ts";
import { install } from "./install.ts";
import { readPins } from "./pins.ts";
import { parseViewport } from "./viewport.ts";
import { wrapperSource } from "./wrapper.ts";

const USAGE = `foresay <command>

  install            download the runtime bundle this package is pinned to into the cache (like \`npx playwright install\`)
  test [--viewport <width>x<height>|none] [playwright test args]
                     run your Playwright tests with the middleware attached, without changing a file: it writes a wrapper config beside yours, runs \`playwright test\` with it, and removes it
                     --viewport sets the window a chromium project with no viewport of its own is laid out in (default: the fleet's, 1920x1009; none keeps Playwright's)
  doctor             say which Playwright and Chromium your tests run in and whether that build has a measured agreement rate, where the bundle is, and whether its parts start

Everything this prints about speech is a prediction, never a reading of NVDA, and never evidence.`;

const CONFIGS = ["playwright.config.ts", "playwright.config.mts", "playwright.config.js", "playwright.config.mjs", "playwright.config.cjs"];

async function main(argv: string[]): Promise<number> {
  const [command, ...rest] = argv;
  if (command === "install") { await install(readPins(), { log: (l) => console.log(`foresay: ${l}`) }); return 0; }
  if (command === "test") return runTests(rest);
  if (command === "doctor") return doctor();
  console.log(USAGE);
  return command ? 1 : 0;
}

async function runTests(commandLine: string[]): Promise<number> {
  const { viewport, rest: withoutViewport } = viewportFrom(commandLine);
  const { path, rest } = configFrom(withoutViewport);
  const wrapper = join(dirname(path), `.foresay.config${path.endsWith(".ts") || path.endsWith(".mts") ? ".ts" : ".mjs"}`);
  writeFileSync(wrapper, wrapperSource(path, viewport));
  try {
    const cli = createRequire(path).resolve("@playwright/test/cli");
    const child = spawn(process.execPath, [cli, "test", "--config", wrapper, ...rest], { stdio: "inherit", cwd: dirname(path) });
    return await new Promise((done) => child.on("exit", (code) => done(code ?? 1)));
  } finally {
    rmSync(wrapper, { force: true });
  }
}

/**
 * `--viewport <W>x<H>` (or `--viewport=<W>x<H>`) is taken out of the arguments, as `--config` is, because Playwright has no such flag: `undefined` when it is not given, `null` for `none`.
 * A value that is not a size, or a flag with none, stops the run with the form to write.
 */
function viewportFrom(commandLine: string[]): ViewportFromResult {
  const rest = commandLine.flatMap((a) => (a.startsWith("--viewport=") ? ["--viewport", a.slice("--viewport=".length)] : [a]));
  const at = rest.indexOf("--viewport");
  if (at === -1) return { viewport: undefined, rest };
  const value = rest.splice(at, 2)[1] ?? "";
  return { viewport: value === "none" ? null : parseViewport(value), rest };
}

function configFrom(commandLine: string[]): ConfigFromResult {
  // `--config=<file>` is read as `--config <file>`: left in the arguments it would override the wrapper, and the run would have no predicted speech.
  const rest = commandLine.flatMap((a) => (a.startsWith("--config=") ? ["--config", a.slice("--config=".length)] : [a]));
  const at = rest.findIndex((a) => a === "-c" || a === "--config");
  const value = at === -1 ? "" : rest.splice(at, 2)[1]!;
  return { path: configAt(value), rest };
}

/** The config file a `--config` value names, read as Playwright reads it: a file, or a directory that holds one. An empty value is the current directory. */
function configAt(value: string): string {
  const named = resolve(value);
  if (!statSync(named, { throwIfNoEntry: false })?.isDirectory()) return named;
  const found = CONFIGS.map((c) => join(named, c)).find(existsSync);
  if (!found) throw new Error(`foresay: no playwright.config.* ${value ? `in ${value}` : "here"}; pass --config <file>`);
  return found;
}

main(process.argv.slice(2)).then((code) => process.exit(code), (error: Error) => { console.error(error.message); process.exit(1); });
