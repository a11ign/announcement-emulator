import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import { dirname, join } from "node:path";

import type { AddOnManifest } from "./commands.types.ts";

/** The add-on that runs Foresay in Playwright tests. Core imports nothing of it: it is looked for where the command is run, and its command is started as a program. */
export const ADD_ON = "@a11ign/foresay-playwright";

/** The command of the add-on that resolves from `directory`, as a file for Node to run, or nothing where the add-on is not installed. */
export function addOnCommand(directory: string = process.cwd()): string | undefined {
  const manifest = resolved(directory);
  if (!manifest) return undefined;
  const { bin } = JSON.parse(readFileSync(manifest, "utf8")) as AddOnManifest;
  return join(dirname(manifest), bin["foresay-playwright"]);
}

function resolved(directory: string): string | undefined {
  try { return createRequire(join(directory, "noop.js")).resolve(`${ADD_ON}/package.json`); } catch { return undefined; }
}
