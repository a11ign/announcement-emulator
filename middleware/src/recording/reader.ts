/**
 * Reads a recording, which is untrusted: a damaged, hostile or unsupported file is refused with one reason (`recording-invalid`) that quotes nothing of it, and the
 * whole file is checked before any of it is given.
 */
import type { SessionEvent } from "../session/session.types.ts";
import { headerProblem, rowProblem } from "./check.ts";
import { linesOf, refused } from "./lines.ts";
import type { InputSink, Reading } from "./reader.types.ts";
import type { Recording, RecordingEnd, RecordingHeader, Row } from "./recording.types.ts";

/** The recording at `path`, without the engine's rows. */
export async function readRecording(path: string): Promise<Recording> {
  return await readWith(path, () => {});
}

/** The recording at `path`, each engine row of it given to `onInput` as it is read. What `onInput` got is to be used only once this has resolved. */
export async function readWith(path: string, onInput: InputSink): Promise<Recording> {
  const reading: Reading = { path, header: null, events: [], input: 0, end: null, onInput };
  for await (const line of linesOf(path)) take(reading, parsed(path, line));
  return whole(reading);
}

function parsed(path: string, line: string): unknown {
  try {
    return JSON.parse(line);
  } catch (error) {
    throw refused(path, "a line of it is not JSON", error);
  }
}

/** Takes `value`, the next line, into `reading`. */
function take(reading: Reading, value: unknown): void {
  if (reading.end) throw refused(reading.path, "it holds more after its end line");
  const problem = reading.header ? rowProblem(value) : headerProblem(value);
  if (problem) throw refused(reading.path, problem);
  if (reading.header) keep(reading, value as Row);
  else Object.assign(reading, { header: value as RecordingHeader });
}

/** Adds `row` to what is read in `reading`. */
function keep(reading: Reading, row: Row): void {
  if (row.row === "event") reading.events.push(row.event as unknown as SessionEvent);
  else if (row.row === "end") Object.assign(reading, { end: row.end as unknown as RecordingEnd });
  else {
    Object.assign(reading, { input: reading.input + 1 });
    reading.onInput(row.input);
  }
}

/**
 * The recording that was read of the file at `path`, where it has its first line (`header`) and its last (`end`), and as many `events` and rows of `input` as that
 * last one says.
 */
function whole({ path, header, events, input, end }: Reading): Recording {
  if (!header || !end) throw refused(path, "it was cut short: it has no end line");
  if (end.events !== events.length || end.input !== input) throw refused(path, "it does not hold as many lines as its end line says");
  return { header, events, end };
}
