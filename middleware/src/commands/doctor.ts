import { doctor } from "../doctor.ts";
import { addOnCommand, resolvedFrom } from "./add-on.ts";
import type { Command } from "./commands.types.ts";

/**
 * Core's checks: the runtime and the installed browser. Where the add-on and Playwright are installed the tests run in Playwright's own browser, so a missing one is said and fails nothing,
 * and the checks of Playwright are the add-on's command.
 */
function runDoctor(): number {
  if (!addOnCommand() || !resolvedFrom(process.cwd(), "@playwright/test/cli")) return doctor();
  const code = doctor({}, () => {});
  console.log("for your Playwright tests, run `npx foresay-playwright doctor`: it says which Playwright and Chromium they run in");
  return code;
}

export const doctorCommand: Command = {
  name: "doctor",
  usage: "  doctor             say where the runtime is and whether its parts start, and which installed browser a session without Playwright would use (what your Playwright tests run in is `foresay-playwright doctor`'s to say)",
  run: runDoctor,
};
