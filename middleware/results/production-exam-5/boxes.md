# The fleet for production-exam-5 (A11-798)

## State read before the submit (2026-12-21 16:34Z)

* `fleet job list`: nothing running (the latest jobs, A11-794's, are done). `fleet lease list`: `none held`, queue empty.
* Drift, read from an up-to-date export of control `origin/main` (`ea46b8b2e`; `/home/agent/repos/control` is stale and its `node_modules` pins worker 0.23.8, so it cannot compare), after `pnpm install --frozen-lockfile`, `node src/fleet-drift.ts`:

```
fleet on the manifest — Windows: 26300.9711; Edge: 156.0.4314.42; NVDA: 2026.1.1; Worker code: d27e9c0806f878a2; Display: 1920x1080; all 10 boxes that answered
not read (unreachable, not a difference): a11y-worker-2, a11y-worker-3, a11y-worker-4, a11y-worker-5, a11y-worker-15
```

The Owner's decision counted 11 answering boxes; 10 answered when read (a11y-worker-6 to 14 and 16). All 10 are on worker 0.23.11's code.

## Job 1: `fj-20261221T163448Z-2f909f`

48 pages x 2 passes, `--boxes ready --passes 2 --steps 600 --probe typing,dialog --freeze freeze.json --label A11-798`, submitted 16:34:48Z on the 10 ready boxes. `fleet lease list` right after the submit (16:35:09Z):

```
leases at 2026-12-21T16:35:09.241Z
  a11y-worker-13,a11y-worker-12,a11y-worker-7,a11y-worker-9,a11y-worker-10,a11y-worker-6,a11y-worker-11,a11y-worker-14,a11y-worker-8,a11y-worker-16  capture  fleet-jobs:fj-20261221T163448Z-2f909f  A11-798  expected end unknown  lapses 2026-12-21T16:40:01.453Z
queue
  empty
```

96 captures, 93 done, 3 failed. Every kept record reads `windowSize` 1920x1080 and `devicePixelRatio` 1 and comes from a box on the manifest.

`a11ign-gate-report` (screenreader-fleet `src/gate-report.ts`, from source):

```
captures                93
failed                   3
withStructure           93
allSweepsSkipped         0
emptyWithStructure       0
dialogAtStart           14
walk endings         {"cycled":45,"stalled":26,"cap":22}
CORRECTNESS: ok
```

## Lost pages, by `rule.md` only (ports are the page server's; `substitutions.json` has the full reasons)

| page | what happened | rule row | result |
|---|---|---|---|
| 18624, 18650, 18674, 18698, 18601, 18625, 18652, 18675 | pass 2 recorded the window title `Taskbar`, pass 1 the page's title (all eight are a box's first capture of the job) | the two passes differ in title | out, never retried; reserves 18608, 18633, 18662, 18689, 18712, 18609, 18634, 18663 take their places in listed order |
| 18661 | pass 1 ended on the browser's own error page (`chrome-error://chromewebdata/`) | browser error page | out, never retried; no reserve is left |
| 18605 | both passes failed: "the page has 1 headings and 82 links, but the structure is empty" | another failed capture | captured again once (job 2), failed again the same way: out; no reserve is left |

**The reserves ran out: the exam has 38 pages, not 40.** 18661 and 18605 are the two missing places. The `Taskbar` title is a capture-side effect, not the pages': it is left to the patterns step.

## Job 2: `fj-20261221T174520Z-395876`

The one recapture of 18605, both passes, submitted 17:45:20Z on a11y-worker-13 and a11y-worker-12 (lease at 17:45:36Z: `a11y-worker-13,a11y-worker-12  capture  fleet-jobs:fj-20261221T174520Z-395876  A11-798`). Both passes failed with the same empty-structure error.

## The freeze

`make_freeze.py check` reports `middleware/runtime has changed since the freeze`: A11-797 (PR #206) merged after the freeze was written. This is expected: Foresay is `origin/main` when the first reading starts, A11-797 included, and `freeze-readings.json` (step 2) says so. No scorer file changed.
