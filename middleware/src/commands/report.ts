/** `foresay report <file> --format html`: a recording as one page, in a file readable by its owner alone, as it holds what the recording holds. */
import { closeSync, openSync, rmSync, writeFileSync } from "node:fs";
import { parseArgs } from "node:util";

import { reportParts } from "../html-report/report.ts";
import { LABEL } from "../label.ts";
import type { Output } from "../open/open.types.ts";
import { outputTo } from "../open/output.ts";
import { printable } from "../printable/printable.ts";
import { MODE } from "../recording/name.ts";
import { readRecording } from "../recording/reader.ts";
import type { Recording } from "../recording/recording.types.ts";
import { ForesayError } from "../session/errors.ts";
import type { Command, ReportArguments } from "./commands.types.ts";

export const REPORT_OPTIONS = { format: { type: "string" }, force: { type: "boolean" } } as const;

export const reportCommand: Command = {
  name: "report",
  usage: `  report <file> [--format html] [--force]
                     write <file>.html, a page of what the recording predicts; --force replaces one that is there`,
  run: (arguments_) => report(arguments_),
};

/** The exit code for `commandLine`: 0 for a report that was written, 1 for a recording or a file that is refused, 2 for a wrong command line. */
async function report(commandLine: string[]): Promise<number> {
  const output = outputTo(process, () => {});
  try {
    return await answered(argumentsOf(commandLine), output);
  } finally {
    await output.flush();
  }
}

function argumentsOf(commandLine: string[]): ReportArguments | null {
  try {
    return parsed(commandLine);
  } catch {
    return null;
  }
}

function parsed(commandLine: string[]): ReportArguments | null {
  const { values, positionals } = parseArgs({ args: commandLine, options: REPORT_OPTIONS, allowPositionals: true, strict: true });
  const [path, ...more] = positionals;
  return path && more.length === 0 && (values.format ?? "html") === "html" ? { path, isForced: values.force ?? false } : null;
}

async function answered(asked: ReportArguments | null, output: Output): Promise<number> {
  if (asked) return await shown(asked, output);
  output.say("foresay: report takes one file and the options --format html and --force");
  return 2;
}

async function shown(asked: ReportArguments, output: Output): Promise<number> {
  try {
    await written(asked, output);
    return 0;
  } catch (error) {
    output.say(printable((error as Error).message));
    return 1;
  }
}

async function written({ path, isForced }: ReportArguments, output: Output): Promise<void> {
  const page = `${path}.html`;
  const recording = await readRecording(path);
  if (isForced) rmSync(page, { force: true });
  write(page, recording);
  output.say(`foresay: ${LABEL}`);
  await output.write(printable(page));
}

/** Writes the report of `recording` to a new file at `page`. One that is there is not written to, through a link either. */
function write(page: string, recording: Recording): void {
  const file = made(page);
  try {
    writeParts(file, recording);
  } catch (error) {
    rmSync(page, { force: true });
    throw error;
  }
}

function writeParts(file: number, recording: Recording): void {
  try {
    for (const part of reportParts(recording)) writeFileSync(file, part);
  } finally {
    closeSync(file);
  }
}

function made(page: string): number {
  try {
    return openSync(page, "wx", MODE);
  } catch (error) {
    throw unopened(page, error as NodeJS.ErrnoException);
  }
}

function unopened(page: string, error: NodeJS.ErrnoException): Error {
  if (error.code !== "EEXIST") return error;
  return new ForesayError("recording-exists", `${page} is there already. Name another recording, or replace the page with --force`, { cause: error });
}
