import { attach } from "../attach/attach.ts";
import type { Command } from "./commands.types.ts";

export const attachCommand: Command = {
  name: "attach",
  usage: `  attach --cdp <endpoint> [--page <identifier or address>] [--no-sweeps] [--lists] [--jsonl]
                     watch one page of a browser that is open already with a debugging port, and print the speech predicted for it until you press Ctrl+C
                     the browser stays open, and nothing in it is opened, navigated or closed`,
  run: (arguments_) => attach(arguments_),
};
