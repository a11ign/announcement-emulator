import { open } from "../open/open.ts";
import type { Command } from "./commands.types.ts";

export const recordCommand: Command = {
  name: "record",
  usage: `  record <address> --output <file> [--with-input] [--force] [the options of open]
                     as open, and keep what is predicted in a file of its own, readable by you alone. What you type is masked, on the screen too
                     --with-input keeps the pages as the engine read them too, so that replay --recompute can run them again; --force replaces a file that is there`,
  run: (arguments_) => open(arguments_, process, "record"),
};
