import { open } from "../open/open.ts";
import type { Command } from "./commands.types.ts";

export const openCommand: Command = {
  name: "open",
  usage: `  open <address> [--browser <path>] [--headless] [--viewport <width>x<height>] [--no-sandbox] [--no-sweeps] [--lists] [--jsonl]
                     open a page in a browser of its own and print the speech predicted for it as you use it, until you close the browser or press Ctrl+C
                     --jsonl writes one event on each line of stdout, and nothing else there`,
  run: (arguments_) => open(arguments_),
};
