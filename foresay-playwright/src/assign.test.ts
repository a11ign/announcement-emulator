/**
 * `assign` searches for a page's test once, not once for each of its records (A11-1203). Its answer must be the old function's, whose logic is kept here and compared over many made cases.
 */
import assert from "node:assert/strict";
import { test } from "node:test";

import type { RuntimeRecord } from "@a11ign/foresay/integration";

import type { MadeCase, Make, Pick, Random, Search } from "./assign.types.ts";
import { assign, LAG_MS } from "./format.ts";
import type { AssignResult, Window } from "./format.types.ts";

/** `assign` as it was at 7a8ace91, over the same `records` and `windows`: the search for an owner is made for every record. */
function assignBefore(records: RuntimeRecord[], windows: Window[]): AssignResult {
  const byWindow = new Map<Window, RuntimeRecord[]>(windows.map((w) => [w, []]));
  const first = firstTimes(records);
  let unassigned = 0;
  for (const record of records) {
    const owner = ownerBefore(record, first, windows);
    if (owner) byWindow.get(owner)?.push(record); else unassigned += 1;
  }
  return { byWindow, unassigned };
}

/** The one of `windows` that owns `record`, by its page's time in `first`. */
function ownerBefore(record: RuntimeRecord, first: Map<number, number>, windows: Window[]): Window | undefined {
  const time = typeof record.page === "number" ? first.get(record.page) as number : (record.kind === "lost" || record.kind === "error" ? record.t : NaN);
  return windows.filter((w) => time >= w.start && time <= w.end + LAG_MS).toSorted((a, b) => b.start - a.start)[0];
}

/** The earliest time of each page of `records`. */
function firstTimes(records: RuntimeRecord[]): Map<number, number> {
  const first = new Map<number, number>();
  for (const { page, t } of records) if (typeof page === "number") first.set(page, Math.min(first.get(page) ?? Infinity, t));
  return first;
}

/** Windows and records made from `seed`. */
function madeCase(seed: number): MadeCase {
  const random = generator(seed);
  const pick = <T>(from: readonly T[]): T => from[Math.floor(random() * from.length)] as T;
  const windows = madeWindows(random, pick);
  return { records: madeRecords(random, pick, madeTimes(windows)), windows };
}

const MODULUS = 2_147_483_647;

/** The Park-Miller generator: the same `seed` makes the same case. The seed is spread first, or the first numbers of small seeds would all be near 0. */
function generator(seed: number): Random {
  let state = (seed * 2_654_435_761) % MODULUS;
  return () => {
    state = (state * 48_271) % MODULUS;
    return state / MODULUS;
  };
}

const several = <T>(most: number, random: Random, make: Make<T>): T[] => Array.from({ length: Math.floor(random() * (most + 1)) }, (_, index) => make(index));

/** Starts drawn with `pick` from a coarse grid, so that windows overlap and start together; a retried test is a second window of the same title. How many there are comes from `random`. */
const madeWindows = (random: Random, pick: Pick): Window[] => several(6, random, (index) => {
  const start = pick([0, 500, 1000, 1500, 3000, 6000]);
  return { title: `test ${index % 4}`, start, end: start + pick([0, 50, 900, 2500]) };
});

/** Times on and 1 ms around every edge of each of the `windows`, and some anywhere. */
const madeTimes = (windows: Window[]): number[] => [-1, 0, 20_000, ...windows.flatMap((w) => [w.start, w.end, w.end + LAG_MS].flatMap((edge) => [edge - 1, edge, edge + 1]))];

/** Records in no order of time, their times drawn with `pick` from `times` or with `random` from anywhere: of pages that several share and pages that have no owner; some have no page, and some no time. */
const madeRecords = (random: Random, pick: Pick, times: number[]): RuntimeRecord[] => several(40, random, (index) => {
  const time = pick([...times, Math.floor(random() * 9000)]);
  const kind = pick(["speech", "speech", "speech", "lost", "error", "sweep"]);
  return { kind, index, ...(random() < 0.95 && { t: time }), ...(random() < 0.75 && { page: pick([-1, 0, 1, 2, 3, 4]) }) } as unknown as RuntimeRecord;
});

/** The whole `answer`, in the order it was given: each window's place in `windows` and its records, and how many records belonged to none. */
const told = (answer: AssignResult, windows: Window[]) => ({ byWindow: Array.from(answer.byWindow, ([owner, records]) => [windows.indexOf(owner), records]), unassigned: answer.unassigned });

test("the answer is the old function's, over made cases with ties, edges, late and reversed records", () => {
  for (let seed = 1; seed <= 500; seed += 1) {
    const { records, windows } = madeCase(seed);
    for (const order of [records, records.toReversed()]) assert.deepStrictEqual(told(assign(order, windows), windows), told(assignBefore(order, windows), windows), `seed ${seed}`);
  }
});

test("no records and no windows give the old function's answer", () => {
  const only: Window[] = [{ title: "only", start: 0, end: 10 }];
  const record = { kind: "speech", t: 5, page: 1 } as unknown as RuntimeRecord;
  assert.deepStrictEqual(told(assign([], only), only), told(assignBefore([], only), only));
  assert.deepStrictEqual(told(assign([record], []), []), { byWindow: [], unassigned: 1 });
});

const ofOnePage = (count: number, time: number) => Array.from({ length: count }, () => ({ kind: "speech", t: time, page: 1 }) as unknown as RuntimeRecord);

/** How often the windows are read to assign `count` records of one page seen at `time`. */
const readsFor = (count: number, time: number) => startsRead((windows) => { assign(ofOnePage(count, time), windows); });

/** How often the windows' `start` is read while `search` looks among them. */
function startsRead(search: Search): number {
  let reads = 0;
  search([0, 100, 200].map((start) => ({ title: `at ${start}`, end: start + 50, get start() { reads += 1; return start; } })));
  return reads;
}

for (const [owner, time] of [["a page with an owner", 120], ["a page with no owner", 90_000]] as const) {
  test(`the windows are searched once for ${owner}, however many records it has`, () => {
    const once = readsFor(1, time);
    assert.ok(once > 0);
    assert.equal(readsFor(100, time), once);
  });
}
