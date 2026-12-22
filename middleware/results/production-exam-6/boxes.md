# The fleet for production-exam-6 (A11-824)

## State read before the submit (2026-12-22 00:46Z)

* `fleet job list`: nothing running (the latest jobs, A11-801's, are done). `fleet lease list`: `none held`, queue empty.
* Drift, read from an export of control `origin/main` (`3de0b4bd2`), after `pnpm install --frozen-lockfile`, `node src/fleet-drift.ts`:

```
fleet on the manifest — Windows: 26300.9711; Edge: 156.0.4314.42; NVDA: 2026.1.1; Worker code: d27e9c0806f878a2; Display: 1920x1080; all 9 boxes that answered
not read (unreachable, not a difference): a11y-worker-2, a11y-worker-3, a11y-worker-4, a11y-worker-5, a11y-worker-15, a11y-worker-16
```

a11y-worker-16 answered for exam 5 and did not here.

## Job: `fj-20261222T011541Z-2065db`

56 pages x 2 passes, `--boxes ready --passes 2 --steps 600 --probe typing,dialog --freeze freeze.json --label A11-824`, submitted 01:15:41Z. `fleet lease list` right after the submit (01:16:06Z):

```
leases at 2026-12-22T01:16:06.999Z
  a11y-worker-13,a11y-worker-9,a11y-worker-10,a11y-worker-7,a11y-worker-8,a11y-worker-11,a11y-worker-12,a11y-worker-14,a11y-worker-6  capture  fleet-jobs:fj-20261222T011541Z-2065db  A11-824  expected end unknown  lapses 2026-12-22T01:20:59.369Z
queue
  empty
```

## Job 1's result

Finished 02:45:00Z: 112 captures, 109 done, 3 failed (18823 both passes: the Tab walk reached its safety limit; 18847 pass 1: did not finish within 620 s). Every record with a capture (109) reads NVDA 2026.1.1, guidepup 0.31.0, capture protocol 38, worker code `d27e9c0806f878a2`, Edge 156.0.4314.42, Windows 26300.9711, `windowSize` 1920x1080 and `devicePixelRatio` 1.

`a11ign-gate-report` (screenreader-fleet `src/gate-report.ts`, from source):

```
captures               109
failed                   3
withStructure          109
allSweepsSkipped         0
emptyWithStructure       0
dialogAtStart           12
walk endings         {"stalled":18,"cycled":59,"cap":32}
CORRECTNESS: ok
```

The fleet's agreement with itself, as the job states it: 10721 of 10846 units (98.8%) on 54 pages.

## Job 2: `fj-20261222T024626Z-3da2cd`, the one recapture

18823 and 18847, both passes, same flags, submitted 02:46:26Z, finished 03:01:41Z, on a11y-worker-10, 13 and 7. 18823 failed both passes again (Tab walk safety limit after 40 and 43 stops). 18847 was captured twice.

`frozen_pages.sh collect` refused the job: its box list includes **a11y-worker-8, which by then reported NVDA 2026.3.2, guidepup 0.41.1 and protocol 43** (the other eight: 2026.1.1, 0.31.0, 38) and ran none of these four captures. The two records of 18847 read the same NVDA, guidepup, protocol, worker code, Edge, Windows, window size and pixel ratio as job 1's, and were written into the records with `frozen_pages.py`'s own functions, without changing the tool.

## Lost pages, by `rule.md` only (`substitutions.json` has the full reasons)

| page | what happened | result |
|---|---|---|
| 18800, 18801, 18824, 18849, 18871, 18894, and 18861 (a reserve) | the two passes differ in window title: one recorded `Taskbar` or `Program Manager` (A11-801) | out, never retried |
| 18847 | on the recapture, one pass recorded `Program Manager` | out, never retried |
| 18823 | failed both passes, and both again | out |

Eight exam places were taken by the reserves 18808, 18832, 18858, 18881, 18903, 18809, 18833 and 18859, in listed order; 18861 was passed over. **40 pages are in the exam.** All 40 have a step plan in their records (`sweep-plans.json` holds them by live address).
