import assert from "node:assert/strict";
import { mkdtempSync, readFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";
import { test } from "node:test";

import type { RuntimeRecord } from "@a11ign/foresay/integration";

import { piecesOf, writeRecords } from "./record-store.ts";

const folder = mkdtempSync(join(tmpdir(), "ae-records-"));
const path = join(folder, "records-0.json");
const LINE_SEPARATOR = "\u{2028}", OUTSIDE_THE_BASIC_PLANE = "\u{1D11E}";

/** What `writeRecords` leaves in the file for `records`; each test writes over it. */
function written(records: RuntimeRecord[]): string {
  writeRecords(path, records);
  return readFileSync(path, "utf8");
}

const record = (t: number, text = "link, Home"): RuntimeRecord => ({ kind: "speech", t, page: 1, text, utterances: [text], node: { role: "link" }, empty: {}, none: [], nothing: null });

const CASES: Record<string, RuntimeRecord[]> = {
  "no record": [],
  "one record": [record(1)],
  "text with line breaks, quotes and other scripts": [record(1, `a\nb\r\n"c"\\n ${LINE_SEPARATOR} é 漢 ${OUTSIDE_THE_BASIC_PLANE}`), record(2)],
  "records over many writes": Array.from({ length: 2000 }, (_, i) => record(i)),
  "one record larger than a write": [record(1), record(2, "x".repeat(200_000)), record(3)],
};

for (const [name, records] of Object.entries(CASES)) {
  test(`the file is the bytes of one JSON text of the whole: ${name}`, () => {
    const isSame = written(records) === JSON.stringify(records, null, 1);
    assert.ok(isSame, "the bytes differ");
  });
}

/** The length of every list that is made into text while `records` is written. */
function listsMadeInto(records: RuntimeRecord[]): number[] {
  const whole = JSON.stringify, lengths: number[] = [];
  restoringStringify(() => {
    JSON.stringify = ((value: unknown[], ...rest: [null, number]) => { lengths.push(value.length); return whole(value, ...rest); }) as typeof JSON.stringify;
    writeRecords(path, records);
  });
  return lengths;
}

/** Runs `act`, which may stand in for `JSON.stringify`, and puts the real one back. */
function restoringStringify(act: VoidFunction): void {
  const whole = JSON.stringify;
  try {
    act();
  } finally { JSON.stringify = whole; }
}

test("no text of all the records is made: each is made into text by itself", () => {
  assert.deepEqual(listsMadeInto([record(1), record(2), record(3)]), [1, 1, 1]);
});

test("short records are gathered into one write, and many into a few", () => {
  const few = [...piecesOf([record(1), record(2), record(3)])];
  const many = [...piecesOf(Array.from({ length: 2000 }, (_, i) => record(i)))];
  assert.equal(few.length, 1);
  assert.ok(many.length > 1 && many.length < 20);
  assert.ok(many.slice(0, -1).every((piece) => piece.length >= 1 << 16));
});
