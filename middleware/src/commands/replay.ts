/** `foresay replay <file>`: a recording's stored predictions, or new ones from its engine rows, as `open` prints a session. Nothing is opened in a browser. */
import { parseArgs } from "node:util";

import { LABEL } from "../label.ts";
import { jsonLine, lines } from "../open/lines.ts";
import type { Lines, Output } from "../open/open.types.ts";
import { outputTo } from "../open/output.ts";
import { printable } from "../printable/printable.ts";
import { replayRecording } from "../recording/replay.ts";
import type { Replayed } from "../recording/replay.types.ts";
import { silence, warnings } from "../recording/told.ts";
import type { SessionEvent } from "../session/session.types.ts";
import type { Command, ReplayArguments } from "./commands.types.ts";

export const REPLAY_OPTIONS = { recompute: { type: "boolean" }, jsonl: { type: "boolean" }, lists: { type: "boolean" } } as const;

export const replayCommand: Command = {
  name: "replay",
  usage: `  replay <file> [--recompute] [--lists] [--jsonl]
                     print the predictions a recording holds; --recompute makes new ones with the installed runtime, from a file recorded --with-input`,
  run: (arguments_) => replay(arguments_),
};

/** The exit code for `commandLine`: 0 for a recording that was printed, 1 for one that is refused or cannot be run again, 2 for a wrong command line. */
async function replay(commandLine: string[]): Promise<number> {
  const output = outputTo(process, () => {});
  try {
    return await answered(argumentsOf(commandLine), output);
  } finally {
    await output.flush();
  }
}

async function answered(asked: ReplayArguments | null, output: Output): Promise<number> {
  if (asked) return await shown(asked, output);
  output.say("foresay: replay takes one file and the options --recompute, --lists and --jsonl");
  return 2;
}

function argumentsOf(commandLine: string[]): ReplayArguments | null {
  try {
    return parsed(commandLine);
  } catch {
    return null;
  }
}

function parsed(commandLine: string[]): ReplayArguments | null {
  const { values, positionals } = parseArgs({ args: commandLine, options: REPLAY_OPTIONS, allowPositionals: true, strict: true });
  const [path, ...more] = positionals;
  return path && more.length === 0 ? { path, ...values } : null;
}

async function shown(asked: ReplayArguments, output: Output): Promise<number> {
  try {
    await print(await replayRecording(asked.path, { recompute: asked.recompute }), asked, output);
    return 0;
  } catch (error) {
    output.say(printable((error as Error).message));
    return 1;
  }
}

async function print(replayed: Replayed, { jsonl, lists: inFull = false }: ReplayArguments, output: Output): Promise<void> {
  for (const line of heading(replayed)) output.say(`foresay: ${printable(line)}`);
  const textOf: Lines = jsonl ? (event) => [jsonLine(event)] : lines({ start: startOf(replayed.events), lists: inFull });
  const printed = replayed.events.flatMap((event) => textOf(event));
  for (const line of printed) await output.write(line);
}

/** What is said ahead of the predictions of `replayed`: what is wrong with the recording first, then what they are. */
function heading(replayed: Replayed): string[] {
  const { header, end, predictions, recomputedWith } = replayed;
  const how = predictions === "stored" ? "stored predictions" : `recomputed with engine ${recomputedWith ?? "unknown"}`;
  const from = `recorded with NVDA ${header.nvda ?? "unknown"}, engine ${header.engine ?? "unknown"}, browser ${header.browserBuild ?? "unknown"}`;
  return [...warnings(end), LABEL, how, from, ...silence(replayed)];
}

/** When the first page of `events` was opened, from which times are counted. */
function startOf(events: SessionEvent[]): number {
  const opened = events.find((event) => event.page?.url && event.page.url !== "about:blank");
  return (opened ?? events[0])?.t ?? 0;
}
