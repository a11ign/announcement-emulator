/** The engine's rows as they go into a recording: from the first to the last that is whole and fits, since rows with one left out could not be run again. */
import { createReadStream, existsSync } from "node:fs";
import { createInterface } from "node:readline";

import type { Copied, TakeRow } from "./input.types.ts";

/** Gives `take` each row of the file at `path`, until one cannot be read or is not taken. `isWhole` is false where that happened, or there was no row. */
export async function copyInput(path: string, take: TakeRow): Promise<Copied> {
  const copied = { rows: 0, isWhole: true };
  for await (const line of linesOfInput(path)) {
    if (!taken(line, take)) return { ...copied, isWhole: false };
    copied.rows += 1;
  }
  return { ...copied, isWhole: copied.rows > 0 };
}

/** Whether the row on `line` was read and `take` took it. */
function taken(line: string, take: TakeRow): boolean {
  const row = parsed(line);
  return row !== null && take(row);
}

/** The lines of the file at `path`; none where the engine made no file. */
function linesOfInput(path: string): AsyncIterable<string> | string[] {
  return existsSync(path) ? createInterface({ input: createReadStream(path, "utf8"), crlfDelay: Infinity }) : [];
}

function parsed(line: string): Record<string, unknown> | null {
  try {
    return JSON.parse(line) as Record<string, unknown>;
  } catch {
    return null;
  }
}
