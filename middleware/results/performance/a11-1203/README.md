# The end of a run (A11-1203)

## Step 1: one search for a page's test

`assign()` (`src/format.ts`) searched every test window for every record. A page's records all have the same answer, so it now searches once a page. A record with no page is still searched for each time.

### Commands, from `middleware/`

* Quick check, the same answer as before: `npx rstest run src/assign.test.ts`
* The whole comparison, outputs compared and then timed: `node results/performance/a11-1203/benchmark-assignment.ts`

### Result

Node v24.21.0, the agents host (16 cores, shared with other work), 2026-12-31 by the assignment's method: medians of 7 alternated runs, in milliseconds.

| Windows | Records | Before | After |
| --- | --- | --- | --- |
| 10 | 1,004 | 0.52 | 0.16 |
| 100 | 10,004 | 6.21 | 0.94 |
| 500 | 50,004 | 104.42 | 4.86 |
| 1,000 | 100,004 | 415.75 | 11.08 |

The complete outputs were equal at every size. The assignment's own figures for 100,004 records, on Node 26, were 113.44 and 5.62 ms. They differ in size and agree in direction.

This is the time of `assign()` alone, in made records. It is under half a second at the largest size here, and says nothing of how long a whole suite takes.

### The targets

* 50% lower p95 prediction latency on large pages: not affected (this runs after the tests).
* 30% lower peak memory: not affected. Step 2 measures it.
* 50% lower drain time at the end of a suite: not affected. The drain is the wait for the runtime, before this runs.

### Checklist

* [x] `assign()` on `main` still searched once a record: yes, at eb21c221.
* [x] The first pass for each page's earliest time is kept, so arrival order is never taken for event order.
* [x] "No owner" is kept too, so a page no test owns is searched once.
* [x] Ties, the lag, record order and one call for each worker are unchanged.
* [x] What is held until the end: step 2, below.

No rejected experiments, and no blockers.

## Step 2: what is held until the end

The reporter now writes `records-<i>.json` a record at a time (`src/record-store.ts`). Before, it made one text of all of a worker's records, a second copy of them at the moment memory is at its highest. The file's bytes are the same.

### Commands, from `middleware/`

* Quick check: `npx rstest run src/record-store.test.ts src/reporter-memory.test.ts`
* The whole comparison: `node results/performance/a11-1203/measure-memory.ts` (about 2 minutes; `--sides`, `--cases` and `--runs` narrow or change it)

### How it is measured

The real reporter, in a Node process of its own, with a stand-in runtime that writes made records over the same pipe as the real one. 1,000 tests on 1 and on 4 workers. `small`: 100 speech records a test (100,000 in all). `sweeps`: one sweep of 1,500 list entries a test. Peak is the process's `maxRSS`; the runtime's own process is not in it (that is A11-1204). The end of run is the time of `onEnd`, the stand-in's drain included. Every run's attachments, annotations, `records-<i>.json` and `run.json` (but for its times) are hashed, and the script stops if two differ.

### Result

Node v24.21.0, the agents host (16 cores, shared with other work), 2027-01-01, before = `8b054f6f` (main): medians of 7 alternated runs a side. Intervals are a 95% bootstrap of the change of the median.

| Case | Peak before (min–max), MB | Peak after, MB | Change [95%] | End before (min–max), ms | End after, ms | Change [95%] |
| --- | --- | --- | --- | --- | --- | --- |
| small, 1 worker | 339 (338–360) | 279 (278–295) | -17.7% [-18.1, -17.5] | 795 (698–849) | 696 (646–780) | -12.5% [-18.7, -1.7] |
| small, 4 workers | 320 (319–321) | 276 (275–276) | -13.6% [-14.0, -13.5] | 693 (654–715) | 650 (568–693) | -6.2% [-10.6, -1.1] |
| sweeps, 1 worker | 480 (470–482) | 378 (372–381) | -21.1% [-21.5, -20.5] | 804 (783–925) | 629 (543–738) | -21.8% [-30.9, -14.7] |
| sweeps, 4 workers | 447 (441–450) | 371 (366–375) | -17.0% [-18.3, -15.7] | 745 (680–930) | 616 (520–838) | -17.4% [-32.6, +12.5] |

### What is held

| Case | Records (heap) | Attachments | `records-<i>.json` |
| --- | --- | --- | --- |
| small | 42 MB | 34 MB | 31 MB on disk |
| sweeps | 78 MB | 100 MB | 49 MB on disk |

The attachments are what Playwright keeps for its own reports, and Foresay cannot let them go. The records are 15% (small) and 21% (sweeps) of the peak after the change. The text of `records-<i>.json` is no longer held. Nothing new goes to disk: the file is the one a run already wrote, of the same size.

### Each change, and its decision

The rule: keep a change only where the median peak falls by at least 10%, the interval excludes no change, and the end of the run takes no more than 5% longer. Figures are the change in median peak for small 1 and 4 workers, then sweeps 1 and 4.

| Change | Measured | Decision |
| --- | --- | --- |
| 1. Group the tests by worker once | against main: +0.3%, 0.0%, +0.3%, -0.3% | Not kept: no memory in it |
| 2. Finish one worker at a time and let its records go (with 1) | against main: +0.2%, -4.5%, +0.4%, -8.5%. On top of 3: 0.0%, -0.1%, +0.5%, -1.4% | Not kept: below 10%, and nothing once 3 is in. The heap after the run falls, the peak does not |
| 3. Write `records-<i>.json` a record at a time | the table above | Kept |
| 4. Keep records on disk as they arrive | not built | Not taken: the records are under a quarter of the peak |

Rejected on the way, both for change 3: parts of 100 records (sweeps -4.8% and -0.1%), and parts of 10 (sweeps -6.7% and -2.3%). A part's text has to be small beside the whole: a sweep record is tens of kilobytes.

### The targets

* 50% lower p95 prediction latency on large pages: not affected (this runs after the tests).
* 30% lower peak memory for the process tree: missed. The reporter's process falls 14% to 21% on made records; the runtime's process is not touched.
* 50% lower drain time at the end of a suite: not affected. The drain is the wait for the runtime. The work after it was 6% to 22% shorter here, on made records.

No prediction changes, and none was measured against NVDA: this compares Foresay's reports with its own from before. No blockers. What the figures suggest next: the attachments are the largest part that grows with a run, and making them smaller would change a report's format, which this ticket may not do.
