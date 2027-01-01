/** The commands of `foresay`, in the order the usage lists them: one file each, and one entry here. */
import type { Command } from "./commands.types.ts";
import { doctorCommand } from "./doctor.ts";
import { installCommand } from "./install.ts";
import { openCommand } from "./open.ts";
import { testCommand } from "./test.ts";

export const COMMANDS: readonly Command[] = [installCommand, openCommand, testCommand, doctorCommand];
