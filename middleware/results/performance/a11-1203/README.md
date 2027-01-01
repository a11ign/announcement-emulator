# The end of a run: one search for a page's test (A11-1203, step 1 of 2)

`assign()` (`src/format.ts`) searched every test window for every record. A page's records all have the same answer, so it now searches once a page. A record with no page is still searched for each time.

## Commands, from `middleware/`

* Quick check, the same answer as before: `npx rstest run src/assign.test.ts`
* The whole comparison, outputs compared and then timed: `node results/performance/a11-1203/benchmark-assignment.ts`

## Result

Node v24.21.0, the agents host (16 cores, shared with other work), 2026-12-31 by the assignment's method: medians of 7 alternated runs, in milliseconds.

| Windows | Records | Before | After |
| --- | --- | --- | --- |
| 10 | 1,004 | 0.52 | 0.16 |
| 100 | 10,004 | 6.21 | 0.94 |
| 500 | 50,004 | 104.42 | 4.86 |
| 1,000 | 100,004 | 415.75 | 11.08 |

The complete outputs were equal at every size. The assignment's own figures for 100,004 records, on Node 26, were 113.44 and 5.62 ms. They differ in size and agree in direction.

This is the time of `assign()` alone, in made records. It is under half a second at the largest size here, and says nothing of how long a whole suite takes.

## The targets

* 50% lower p95 prediction latency on large pages: not affected (this runs after the tests).
* 30% lower peak memory: not affected. Step 2 measures it.
* 50% lower drain time at the end of a suite: not affected. The drain is the wait for the runtime, before this runs.

## Checklist

* [x] `assign()` on `main` still searched once a record: yes, at eb21c221.
* [x] The first pass for each page's earliest time is kept, so arrival order is never taken for event order.
* [x] "No owner" is kept too, so a page no test owns is searched once.
* [x] Ties, the lag, record order and one call for each worker are unchanged.
* [ ] What is held until the end: step 2.

No rejected experiments, and no blockers.
