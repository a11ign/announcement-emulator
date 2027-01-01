import { install } from "../install.ts";
import { readPins } from "../pins.ts";
import type { Command } from "./commands.types.ts";

export const installCommand: Command = {
  name: "install",
  usage: "  install            download the runtime bundle this package is pinned to into the cache (like `npx playwright install`)",
  run: installRuntime,
};

async function installRuntime(): Promise<number> {
  await install(readPins(), { log: say });
  say("that is the prediction runtime only: Foresay downloads no browser. `npx foresay doctor` says which browser it finds.");
  return 0;
}

function say(line: string): void {
  console.log(`foresay: ${line}`);
}
