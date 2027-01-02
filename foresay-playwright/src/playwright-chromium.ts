import { existsSync, readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { basename, dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

import type { BrowsersJson, ExecutablePathOfCore, InstalledAtResult, LocatePlaywrightResult, PlaywrightChromium, ShippedBrowser, WithVersion } from "./playwright-chromium.types.ts";

const shipped = (browsers: BrowsersJson["browsers"], name: string): ShippedBrowser | null => {
  const entry = browsers.find((b) => b.name === name);
  return entry?.browserVersion ? { revision: entry.revision, build: entry.browserVersion } : null;
};

/**
 * The team's Playwright, resolved from the first of `from` that has one: by default the working directory (the directory of the config when Playwright is run from it), then where this package is
 * installed (a monorepo run from its root with `-c e2e/playwright.config.ts` has `@playwright/test` beside the package, not at the root). The Chromium that matters is the one the team's
 * `@playwright/test` installs. Null when none can be read; nothing here may break a run.
 */
export function readPlaywright(...from: string[]): PlaywrightChromium | null {
  for (const directory of searched(from)) {
    const found = readPlaywrightFrom(directory);
    if (found) return found;
  }
  return null;
}

/** Whether `@playwright/test` is installed where `readPlaywright` looks (the directories of `from`, as there), whatever can be read of it. */
export function playwrightResolves(...from: string[]): boolean {
  return searched(from).some((directory) => {
    try { return createRequire(join(directory, "noop.js")).resolve("@playwright/test/package.json") !== ""; } catch { return false; }
  });
}

const searched = (from: string[]): string[] => (from.length > 0 ? from : [process.cwd(), dirname(fileURLToPath(import.meta.url))]);

function readPlaywrightFrom(from: string): PlaywrightChromium | null {
  try {
    const { version, corePackage } = locatePlaywright(from);
    const browsers = (JSON.parse(readFileSync(join(dirname(corePackage), "browsers.json"), "utf8")) as BrowsersJson).browsers;
    const chromium = shipped(browsers, "chromium");
    if (!chromium) return null;
    const headlessShell = shipped(browsers, "chromium-headless-shell");
    const executablePath = executablePathOf(createRequire(corePackage)(dirname(corePackage)));
    return { version, chromium, headlessShell, executablePath, ...installedAt(executablePath, headlessShell) };
  } catch {
    return null;
  }
}

/** The team's `@playwright/test` and the `playwright-core` it brings, found by the way Node would resolve them from the team's directory. */
function locatePlaywright(from: string): LocatePlaywrightResult {
  const testPackage = createRequire(join(from, "noop.js")).resolve("@playwright/test/package.json");
  const version = (JSON.parse(readFileSync(testPackage, "utf8")) as WithVersion).version;
  const corePackage = createRequire(createRequire(testPackage).resolve("playwright/package.json")).resolve("playwright-core/package.json");
  return { version, corePackage };
}

function installedAt(executablePath: string | null, headlessShell: ShippedBrowser | null): InstalledAtResult {
  const root = executablePath ? browsersRoot(executablePath) : null;
  return {
    fullInstalled: !!executablePath && existsSync(executablePath),
    shellInstalled: !!root && !!headlessShell && existsSync(join(root, `chromium_headless_shell-${headlessShell.revision}`)),
  };
}

function executablePathOf(core: ExecutablePathOfCore): string | null {
  try { return core.chromium?.executablePath?.() || null; } catch { return null; }
}

/** The directory Playwright keeps its browsers in: the parent of the `chromium-<revision>` directory the full Chromium's path runs through. */
export function browsersRoot(executablePath: string): string | null {
  let directory = dirname(executablePath);
  while (dirname(directory) !== directory) {
    if (/^chromium-\d+$/.test(basename(directory))) return dirname(directory);
    directory = dirname(directory);
  }
  return null;
}
