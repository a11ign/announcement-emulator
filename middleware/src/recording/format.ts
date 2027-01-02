/** The recording format, version 1: gzip over JSON lines. A header, then the events, then the engine's rows where they were asked for, then an end line. */
import type { Limits } from "./recording.types.ts";

export const FORMAT = "foresay-recording";
export const FORMAT_VERSION = 1;

/** The version of the engine's rows that the installed engine reads (runtime/main.py `Recording.VERSION`). */
export const INPUT_VERSION = 2;

export const LIMITS: Limits = { bytes: 512 * 2 ** 20, lineBytes: 16 * 2 ** 20, rows: 2_000_000, depth: 64, values: 10_000_000 };

/** Room that a writer keeps for the end line. */
export const END_BYTES = 4096;
