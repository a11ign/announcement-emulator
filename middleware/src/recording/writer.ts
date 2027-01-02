/**
 * A recording as it is written: to `<path>.part`, made for this writer with mode 0600, and given its name only when it is whole. A command that is killed leaves the
 * `.part` file, which has no end line and is refused. Lines that a reader would refuse, for their shape or for how much the file then holds, are not written.
 */
import { createWriteStream, fstatSync, openSync, rmSync, statSync, type WriteStream } from "node:fs";
import { finished } from "node:stream/promises";
import { createGzip, type Gzip } from "node:zlib";

import { ForesayError } from "../session/errors.ts";
import { headerProblem, rowProblem, valuesIn } from "./check.ts";
import { END_BYTES, LIMITS } from "./format.ts";
import { giveName, MODE } from "./name.ts";
import type { RecordingHeader, RecordingOptions, Row } from "./recording.types.ts";
import type { Failed, Refusal, Room } from "./writer.types.ts";

const WHOLE: Room = { bytes: LIMITS.bytes, rows: LIMITS.rows };
/** Room is kept for the end line. */
const BEFORE_THE_END: Room = { bytes: LIMITS.bytes - END_BYTES, rows: LIMITS.rows - 1 };

export class RecordingFile {
  private readonly options: RecordingOptions;
  private readonly part: string;
  private readonly out: WriteStream;
  private readonly gzip: Gzip = createGzip();
  private readonly done: Promise<unknown>;
  private bytes = 0;
  private rows = 0;
  private values = 0;
  /** The file this writer made, by its number: a name says nothing of whose file it is now. */
  private readonly made: number;

  /** Opens the file for `options`, or refuses: where it cannot be written, or is there and is not to be replaced. `failed` is told of a write that fails later. */
  constructor(options: RecordingOptions, failed: Failed) {
    this.options = options;
    this.part = `${options.path}.part`;
    const fd = openPart(options, this.part);
    this.made = fstatSync(fd).ino;
    this.out = createWriteStream(this.part, { fd });
    this.gzip.pipe(this.out);
    this.done = Promise.all([finished(this.gzip, { readable: false }), finished(this.out)]);
    this.gzip.on("error", failed);
    this.out.on("error", failed);
    void Promise.allSettled([this.done]);
  }

  header(header: RecordingHeader): void {
    const problem = headerProblem(header);
    if (problem) throw new ForesayError("recording-failed", `the recording could not be started: ${problem}`);
    this.line(JSON.stringify(header));
  }

  /** Writes `row`, or says why not, as a reader would refuse the file with it: it has no room left, or `row` is not of the shape it holds. */
  add(row: Row): Refusal | null {
    const line = JSON.stringify(row);
    const room = row.row === "end" ? WHOLE : BEFORE_THE_END;
    const written = JSON.parse(line) as Row;
    if (rowProblem(written) !== null) return "event-refused";
    const values = written.row === "event" ? valuesIn(written.event) : 0;
    if (!this.hasRoom(line, room) || this.values + values > LIMITS.values) return "limit-reached";
    this.values += values;
    this.line(line);
    return null;
  }

  /** Whether `line` fits in the room left of `bytes` and `rows`. */
  private hasRoom(line: string, { bytes, rows }: Room): boolean {
    const size = Buffer.byteLength(line) + 1;
    return size <= LIMITS.lineBytes && this.bytes + size <= bytes && this.rows < rows;
  }

  private line(line: string): void {
    this.bytes += Buffer.byteLength(line) + 1;
    this.rows += 1;
    this.gzip.write(`${line}\n`);
  }

  /** Ends the file and gives it its name. A name taken since the start is not written over unless that was asked for: the `.part` file is then left. */
  async keep(): Promise<void> {
    this.gzip.end();
    await this.done;
    if (!this.isOurs()) throw new ForesayError("recording-failed", `${this.part} was taken over by another recording`);
    giveName(this.part, this.options);
  }

  /** Removes what was written: a session that did not start, or a disk that is full. */
  discard(): void {
    this.gzip.destroy();
    this.out.destroy();
    if (this.isOurs()) rmSync(this.part, { force: true });
  }

  private isOurs(): boolean {
    return statSync(this.part, { throwIfNoEntry: false })?.ino === this.made;
  }
}

/** Opens `part`, which is made for this writer. One that is there is another writer's, unless the `overwrite` of the options says to replace what is at `path`. */
function openPart({ path, overwrite }: RecordingOptions, part: string): number {
  const there = statSync(path, { throwIfNoEntry: false });
  if (there?.isDirectory()) throw new ForesayError("recording-failed", `${path} is a folder, not a file for a recording`);
  if (overwrite) rmSync(part, { force: true });
  else if (there) throw new ForesayError("recording-exists", `${path} is there already, and a recording cannot be made again`);
  return madeNew(part);
}

function madeNew(part: string): number {
  try {
    return openSync(part, "wx", MODE);
  } catch (error) {
    throw unopened(part, error as NodeJS.ErrnoException);
  }
}

function unopened(part: string, error: NodeJS.ErrnoException): ForesayError {
  if (error.code !== "EEXIST") return new ForesayError("recording-failed", `the recording cannot be written: ${error.message}`, { cause: error });
  return new ForesayError("recording-exists", `${part} is there: another recording is being written to it, or a command that was killed left it`, { cause: error });
}
