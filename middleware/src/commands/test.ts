import { spawn } from "node:child_process";
import { once } from "node:events";
import { statSync } from "node:fs";
import { dirname, resolve } from "node:path";

import { ADD_ON, addOnCommand } from "./add-on.ts";
import type { Command } from "./commands.types.ts";

const NO_ADD_ON = `foresay: \`foresay test\` runs your Playwright tests, and ${ADD_ON} is not installed here. Install it with \`npm i -D ${ADD_ON} @playwright/test\` and \`npx playwright install chromium\`.
foresay: to read a page with no tests and no Playwright, run \`npx foresay open <address>\`.`;

/** Runs the add-on's `test` over `commandLine`, in the same terminal, and gives its exit code. */
async function runTests(commandLine: string[]): Promise<number> {
  const command = addOnCommand(configFolder(commandLine)) ?? addOnCommand();
  if (!command) throw new Error(NO_ADD_ON);
  const child = spawn(process.execPath, [command, "test", ...commandLine], { stdio: "inherit" });
  const [code] = (await once(child, "exit")) as [number | null];
  return code ?? 1;
}

/** The folder of the config that `commandLine` names, where a project of several packages installs what its tests need; the current directory where it names none. */
function configFolder(commandLine: string[]): string {
  const at = commandLine.findIndex((argument) => argument === "-c" || argument === "--config");
  const joined = commandLine.find((argument) => argument.startsWith("--config="));
  const named = resolve((at === -1 ? joined?.slice("--config=".length) : commandLine[at + 1]) ?? "");
  return statSync(named, { throwIfNoEntry: false })?.isDirectory() ? named : dirname(named);
}

export const testCommand: Command = {
  name: "test",
  usage: `  test [--viewport <width>x<height>|none] [playwright test args]
                     run your Playwright tests with the middleware attached, without changing a file: it writes a wrapper config beside yours, runs \`playwright test\` with it, and removes it
                     --viewport sets the window a chromium project with no viewport of its own is laid out in (default: 1920x1009, the size the agreement figures are measured at; none keeps Playwright's)
                     it is the command of ${ADD_ON}, which has to be installed where you run it, or beside the config you name, unless your version of @a11ign/foresay brings it`,
  run: runTests,
};
