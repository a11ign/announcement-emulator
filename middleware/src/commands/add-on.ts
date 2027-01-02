import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { dirname, join } from "node:path";

import type { AddOnManifest } from "./commands.types.ts";

/** The add-on that runs Foresay in Playwright tests. Core imports nothing of it: it is looked for in the project a command is about, and its command is started as a program. */
export const ADD_ON = "@a11ign/foresay-playwright";

/** The command of the add-on that resolves from `directory`, as a file for Node to run, or nothing where the add-on is not installed. */
export function addOnCommand(directory: string = process.cwd()): string | undefined {
  const manifest = resolvedFrom(directory, `${ADD_ON}/package.json`);
  if (!manifest) return undefined;
  const { bin } = JSON.parse(readFileSync(manifest, "utf8")) as AddOnManifest;
  return join(dirname(manifest), bin["foresay-playwright"]);
}

/** The file that `request` names for a module in `directory`, or nothing where it does not resolve from there. */
export function resolvedFrom(directory: string, request: string): string | undefined {
  const asking = join(directory, "noop.js");
  try { return createRequire(asking).resolve(request); } catch { return undefined; }
}
