import { createRequire } from "node:module";
import { join } from "node:path";

import { doctor } from "../doctor.ts";
import { addOnCommand } from "./add-on.ts";
import type { Command } from "./commands.types.ts";

/**
 * Core's checks: the runtime and the installed browser. Where the add-on is installed the tests run in Playwright's own browser, so a missing one is said and fails nothing,
 * and the checks of Playwright are the add-on's command.
 */
function runDoctor(): number {
  if (!addOnCommand() || !hasPlaywright()) return doctor();
  const code = doctor({}, () => {});
  console.log("for your Playwright tests, run `npx foresay-playwright doctor`: it says which Playwright and Chromium they run in");
  return code;
}

/** Whether the project in the current directory has the Playwright whose browser the add-on's tests run in. */
function hasPlaywright(): boolean {
  const here = join(process.cwd(), "noop.js");
  try { return Boolean(createRequire(here).resolve("@playwright/test/cli")); } catch { return false; }
}

export const doctorCommand: Command = {
  name: "doctor",
  usage: "  doctor             say where the runtime is and whether its parts start, and which installed browser a session without Playwright would use",
  run: runDoctor,
};
