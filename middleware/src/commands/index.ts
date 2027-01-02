/** The commands of `foresay`, in the order the usage lists them: one file each, and one entry here. */
import { attachCommand } from "./attach.ts";
import type { Command } from "./commands.types.ts";
import { diffCommand } from "./diff.ts";
import { doctorCommand } from "./doctor.ts";
import { installCommand } from "./install.ts";
import { mcpCommand } from "./mcp.ts";
import { openCommand } from "./open.ts";
import { recordCommand } from "./record.ts";
import { replayCommand } from "./replay.ts";
import { reportCommand } from "./report.ts";
import { testCommand } from "./test.ts";

export const COMMANDS: readonly Command[] = [installCommand, openCommand, attachCommand, recordCommand, replayCommand, diffCommand, reportCommand, mcpCommand, testCommand, doctorCommand];
