/** The name of a recording that is whole. */
import { closeSync, linkSync, openSync, readFileSync, renameSync, rmSync, writeFileSync } from "node:fs";

import { ForesayError } from "../session/errors.ts";
import type { Link } from "./name.types.ts";
import type { RecordingOptions } from "./recording.types.ts";

/** A recording is readable by its owner alone. */
export const MODE = 0o600;

/**
 * Gives the whole file at `part` the name `path`: by a rename where `overwrite` says it may replace one, else by a hard `link`, which fails where the name is taken,
 * or by a copy that does.
 */
export function giveName(part: string, { path, overwrite }: RecordingOptions, link: Link = linkSync): void {
  if (overwrite) {
    renameSync(part, path);
    return;
  }
  linkOrCopy(part, path, link);
  rmSync(part, { force: true });
}

/** Makes `path` hold what is at `part`, by `link` where the folder takes one. */
function linkOrCopy(part: string, path: string, link: Link): void {
  try {
    link(part, path);
  } catch (error) {
    copyWhereFree(part, path, error as NodeJS.ErrnoException);
  }
}

/** For a folder that takes no hard link, as `error` says, unless it says that the name `path` is taken: the recording then stays at `part`. */
function copyWhereFree(part: string, path: string, error: NodeJS.ErrnoException): void {
  if (error.code === "EEXIST") throw new ForesayError("recording-exists", `${path} was made meanwhile; the recording is in ${part}`, { cause: error });
  copy(part, path);
}

/** Copies `part` to `path`, which must not be there. A copy that is not whole is removed: it was made here. */
function copy(part: string, path: string): void {
  const file = openSync(path, "wx", MODE);
  try {
    writeAll(file, part);
  } catch (error) {
    rmSync(path, { force: true });
    throw error;
  }
}

function writeAll(file: number, part: string): void {
  try {
    writeFileSync(file, readFileSync(part));
  } finally {
    closeSync(file);
  }
}
