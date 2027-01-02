/** `foresay diff <before> <after>`: what two recordings predict differently. Its exit codes are those of `diff`. */
import { parseArgs } from "node:util";

import { compareRecordings } from "../comparison/compare.ts";
import type { ComparedPage, ComparedSide, Comparison, Difference } from "../comparison/comparison.types.ts";
import { LABEL } from "../label.ts";
import type { Output } from "../open/open.types.ts";
import { outputTo } from "../open/output.ts";
import { printable } from "../printable/printable.ts";
import { readRecording } from "../recording/reader.ts";
import { NOTHING, warnings } from "../recording/told.ts";
import type { Command } from "./commands.types.ts";

const MARKS: Record<Difference["change"], string> = { added: "+", omitted: "-", moved: "~" };

const ONLY: Record<ComparedPage["in"], string> = { both: "", before: " (only in the first)", after: " (only in the second)" };

export const diffCommand: Command = {
  name: "diff",
  usage: `  diff <before> <after>
                     print what two recordings predict differently: - left out, + added, ~ moved; exit 0 for no difference, 1 for one, 2 if they cannot be compared`,
  run: (arguments_) => diff(arguments_),
};

async function diff(commandLine: string[]): Promise<number> {
  const output = outputTo(process, () => {});
  try {
    return await answered(pathsOf(commandLine), output);
  } finally {
    await output.flush();
  }
}

function pathsOf(commandLine: string[]): [string, string] | null {
  try {
    return twoOf(parseArgs({ args: commandLine, options: {}, allowPositionals: true, strict: true }).positionals);
  } catch {
    return null;
  }
}

function twoOf([before, after, ...more]: string[]): [string, string] | null {
  return before && after && more.length === 0 ? [before, after] : null;
}

async function answered(paths: [string, string] | null, output: Output): Promise<number> {
  if (paths) return await compared(paths, output);
  output.say("foresay: diff takes two recordings and no options");
  return 2;
}

async function compared(paths: [string, string], output: Output): Promise<number> {
  try {
    return await printed(paths, output);
  } catch (error) {
    return refused(output, error as Error);
  }
}

function refused(output: Output, { message }: Error): number {
  output.say(printable(message));
  return 2;
}

async function printed(paths: [string, string], output: Output): Promise<number> {
  const comparison = compareRecordings(await readRecording(paths[0]), await readRecording(paths[1]));
  for (const line of told(comparison, paths)) await output.write(printable(line));
  return comparison.pages.length > 0 ? 1 : 0;
}

/** The lines of `comparison` of the files at `beforePath` and `afterPath`: what is wrong with either first, then what each is, the differences, and the counts. */
function told(comparison: Comparison, [beforePath, afterPath]: [string, string]): string[] {
  const { before, after, pages } = comparison;
  return [
    ...flagged("first", before), ...flagged("second", after),
    LABEL,
    madeBy(`first:  ${beforePath}`, before), madeBy(`second: ${afterPath}`, after),
    ...pages.flatMap((page) => [`page ${page.path}${ONLY[page.in]}`, ...page.differences.map((each) => `  ${MARKS[each.change]} ${each.cause.padEnd(6)}  ${each.text}`)]),
    counts(comparison),
  ];
}

function flagged(which: string, { end }: ComparedSide): string[] {
  return warnings(end).map((warning) => `! the ${which}: ${warning.replace(/^! /, "")}`);
}

function madeBy(name: string, { header, sites }: ComparedSide): string {
  const from = `NVDA ${header.nvda ?? "unknown"}, engine ${header.engine ?? "unknown"}, browser ${header.browserBuild ?? "unknown"}`;
  return `${name} (${[from, ...sites].join(", ")})`;
}

function counts({ before, after, added, omitted, moved }: Comparison): string {
  if (before.lines === 0 && after.lines === 0) return NOTHING.replace("this recording", "either recording");
  if (added + omitted + moved > 0) return `${added} added, ${omitted} left out, ${moved} moved`;
  const whole = before.end.complete && after.end.complete;
  return whole ? "no difference in what is predicted" : "no difference in what the two hold, and not all is in them";
}
