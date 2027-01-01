// The assignment's benchmark of `assign` (A11-1203): the old function beside the one in src/format.ts, over made records. From middleware/: node results/performance/a11-1203/benchmark-assignment.ts
import assert from "node:assert/strict";

import { assign, LAG_MS } from "../../../src/format.ts";
import type { AssignResult, Window } from "../../../src/format.types.ts";
import type { RuntimeRecord } from "../../../src/runtime.types.ts";

/** `assign` as it was at 7a8ace91. */
function assignBefore(records: RuntimeRecord[], windows: Window[]): AssignResult {
  const byWindow = new Map<Window, RuntimeRecord[]>(windows.map((w) => [w, []]));
  const first = new Map<number, number>();
  for (const r of records) if (typeof r.page === "number") first.set(r.page, Math.min(first.get(r.page) ?? Infinity, r.t));
  let unassigned = 0;
  for (const r of records) {
    const t = typeof r.page === "number" ? first.get(r.page)! : (r.kind === "lost" || r.kind === "error" ? r.t : NaN);
    const owner = windows.filter((w) => t >= w.start && t <= w.end + LAG_MS).sort((a, b) => b.start - a.start)[0];
    if (owner) byWindow.get(owner)!.push(r); else unassigned += 1;
  }
  return { byWindow, unassigned };
}

const RUNS = 7;

/** `count` windows 1,500 ms apart and 900 ms long, 100 records a page from start + 2,000 ms down to start + 20 ms, and one record each of: page-less lost, page-less error, page-less other, a page of no test. */
function made(count: number): { records: RuntimeRecord[]; windows: Window[] } {
  const windows = Array.from({ length: count }, (_, i) => ({ title: `test ${i}`, start: i * 1500, end: i * 1500 + 900 }));
  const records = windows.flatMap(({ start }, page) => Array.from({ length: 100 }, (_, j) => ({ page, t: start + 2000 - j * 20, kind: "speech" })));
  const others = [{ kind: "lost", t: 1600 }, { kind: "error", t: -1 }, { kind: "other", t: 0 }, { kind: "speech", page: -1, t: -1 }];
  return { records: [...records, ...others] as RuntimeRecord[], windows };
}

const median = (times: number[]) => times.toSorted((a, b) => a - b)[Math.floor(times.length / 2)]!;

console.log(`Node ${process.version}, medians of ${RUNS} alternated runs, ms\nwindows records before after`);
for (const count of [10, 100, 500, 1000]) {
  const { records, windows } = made(count);
  assert.deepStrictEqual(assign(records, windows), assignBefore(records, windows));
  const sides = [{ run: assignBefore, times: [] as number[] }, { run: assign, times: [] as number[] }];
  for (let i = 0; i < RUNS; i += 1) {
    for (const side of i % 2 ? sides.toReversed() : sides) {
      const start = performance.now();
      const result = side.run(records, windows);
      side.times.push(performance.now() - start);
      assert.equal(result.unassigned, 3);
    }
  }
  console.log(count, records.length, ...sides.map((side) => median(side.times).toFixed(2)));
}
