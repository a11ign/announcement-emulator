import { closeSync, openSync, writeFileSync } from "node:fs";

import type { RuntimeRecord } from "@a11ign/foresay/integration";

/** How much of the records' text is gathered before it is written. */
const WRITTEN_AT = 1 << 16;

/**
 * Writes `records` to `path` as the bytes of `JSON.stringify(records, null, 1)`, without ever holding the text of the whole, which at the end of a large run was a second copy of every record (A11-1203).
 */
export function writeRecords(path: string, records: readonly RuntimeRecord[]): void {
  const file = openSync(path, "w");
  try {
    for (const piece of piecesOf(records)) writeFileSync(file, piece);
  } finally { closeSync(file); }
}

/** The text of `records` as one list, in pieces of about `WRITTEN_AT` characters, so that a large run is not a write for each record. */
export function* piecesOf(records: readonly RuntimeRecord[]): Generator<string> {
  let piece = "[";
  for (const [at, record] of records.entries()) {
    piece += itemText(record, at);
    piece = yield* whenFull(piece);
  }
  yield records.length > 0 ? `${piece}\n]` : "[]";
}

/** Gives `piece` to be written once it is long enough, and returns what is still gathered. */
function* whenFull(piece: string): Generator<string, string> {
  if (piece.length < WRITTEN_AT) return piece;
  yield piece;
  return "";
}

/** `record` as it stands at place `at` of the list: the text of a list of one, less that list's brackets, so the layout is Node's own. */
function itemText(record: RuntimeRecord, at: number): string {
  const alone = JSON.stringify([record], null, 1).slice(1, -2);
  return at > 0 ? `,${alone}` : alone;
}
