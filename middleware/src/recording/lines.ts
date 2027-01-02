/** The lines of a recording's file, within the limits of the format. Nothing is unpacked past a limit. */
import { createReadStream, statSync } from "node:fs";
import { createGunzip, type Gunzip } from "node:zlib";

import { ForesayError } from "../session/errors.ts";
import { LIMITS } from "./format.ts";
import type { Held, Unpacking } from "./lines.types.ts";

const NEWLINE = 10;

export const refused = (path: string, reason: string, cause?: unknown): ForesayError => new ForesayError("recording-invalid", `${path} is refused: ${reason}`, { cause });

/** The lines of the gzip file at `path`. */
export async function* linesOf(path: string): AsyncGenerator<string> {
  yield* unpackedLines(path, fileSize(path));
}

/** The lines of the file at `path`, of `size` bytes, as it unpacks. */
async function* unpackedLines(path: string, size: number): AsyncGenerator<string> {
  const { packed, unpacked } = unpacking(path);
  try {
    yield* split(path, unpacked, size);
  } catch (error) {
    throw asRefusal(path, error);
  } finally {
    packed.destroy();
    unpacked.destroy();
  }
}

/** The file at `path` read, and what it unpacks to. */
function unpacking(path: string): Unpacking {
  const packed = createReadStream(path), unpacked = createGunzip();
  packed.on("error", (error) => unpacked.destroy(error));
  packed.pipe(unpacked);
  return { packed, unpacked };
}

/** The size of the file at `path`. A pipe or a device is refused: one could be read for ever. */
function fileSize(path: string): number {
  const found = statSync(path, { throwIfNoEntry: false });
  if (!found) throw refused(path, "there is no such file");
  if (!found.isFile()) throw refused(path, "it is not a file");
  return found.size;
}

/** The lines that `unpacked` gives of the `size` bytes of the file at `path`, which has no other content than them. */
async function* split(path: string, unpacked: Gunzip, size: number): AsyncGenerator<string> {
  const held: Held = { path, parts: [], lineBytes: 0, bytes: 0, rows: 0 };
  for await (const chunk of unpacked as AsyncIterable<Buffer>) yield* linesIn(held, chunk);
  if (held.lineBytes > 0 || unpacked.bytesWritten !== size) throw refused(path, "it holds more than its lines, or ends in the middle of one");
}

/** The lines that end in `chunk`, with what was `held` of the first; the rest of it is held. */
function* linesIn(held: Held, chunk: Buffer): Generator<string> {
  Object.assign(held, { bytes: held.bytes + chunk.length });
  if (held.bytes > LIMITS.bytes) throw refused(held.path, "it unpacks to more than a recording may hold");
  let from = 0;
  for (let end = chunk.indexOf(NEWLINE); end >= 0; end = chunk.indexOf(NEWLINE, from)) {
    yield lineEnding(held, chunk.subarray(from, end));
    from = end + 1;
  }
  hold(held, chunk.subarray(from));
}

/** The whole line of which `last` is the end, after what is `held` of it. */
function lineEnding(held: Held, last: Buffer): string {
  hold(held, last);
  const line = Buffer.concat(held.parts).toString("utf8");
  Object.assign(held, { parts: [], lineBytes: 0, rows: held.rows + 1 });
  if (held.rows > LIMITS.rows) throw refused(held.path, "it holds too many lines");
  return line;
}

/** Keeps in `held` the `part` of the line that is being read. */
function hold(held: Held, part: Buffer): void {
  held.parts.push(part);
  Object.assign(held, { lineBytes: held.lineBytes + part.length });
  if (held.lineBytes > LIMITS.lineBytes) throw refused(held.path, "a line of it is too long");
}

function asRefusal(path: string, error: unknown): ForesayError {
  return error instanceof ForesayError ? error : refused(path, "it is damaged or cut short, and does not unpack", error);
}
