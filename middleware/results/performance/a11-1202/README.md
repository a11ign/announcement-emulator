# A11-1202, step 1: the replay half of the benchmark

## Commands

* `python3 middleware/benchmark/compare.py <base> [<candidate>]`: counts, then times and memory. `result.json` and `result.md` go to `middleware/test-results/benchmark`.
* `pnpm run benchmark:quick` (in `middleware`): the same against `origin/main`.
* `--counts-only`: what the pull request's check `benchmark-quick` runs.
* `--layout <folder>`: the bundle's Python and NVDA's source; `--base-layout <folder>` where the candidate moved NVDA's pin.
* Exit status: 0 nothing slower, 1 something slower or a limit passed, 2 a side failed, 3 inconclusive.

## The limits

[calibration.md](calibration.md): 1.25 over the base's counts, 2.5 for growth from 1,000 to 2,000 nodes, checked over ten merges.

A change that is meant to cost more adds `middleware/benchmark/accepted/<ticket>.json`: `[{"kind": "base" or "growth", "case", "stage", "metric": "calls", "limit", "reason"}]`. It counts only in the pull request that adds it. A growth that the base already has is not the next change's.

## A full timed run on the agents host

1 January 2027, `8b054f6f` against this branch, seven pairs, 16 cores, load 7 to 10 while it ran. About 50 minutes.

* **Inconclusive**, with the same predictions. The noise floor (the base against itself) was 0.444: on this host under that load a time has to move by more than 44% before it is called slower. An earlier run gave 0.520.
* The floor is one figure for the whole run, the widest of any interval. Peak memory moves by under 1% and is still held to it. A floor for each figure would say more.
* Medians of that run, base: conversion of 2,373 nodes 149 ms warm; transport 47 ms; event to prediction 250 ms (p95 852 ms); peak memory of the process tree 165 MB.
* The predictor makes about 98% of the calls of a replay of the 2,373-node page: 33.3 million of 33.8 million.

## What step 1 does not do

The browser half, the heavy cases (`--full`), the manual workflow, `propose.py`, the baseline of `main` and the page for operators are step 2, below. No speed was changed here.

# Step 2: the browser half, the heavy cases and the first baseline

The operator's page is [benchmark/README.md](../../../benchmark/README.md). No file of the runtime or of the package's source changed, but a test.

## The baseline

1 January 2027, on the agents host (AMD Ryzen 7 6800H, 16 cores, 30 GB), which was shared: load 4 to 6, and under 1 GB free at times. **No time here is a quiet machine's.** Made before the rule that fewer than three pairs say nothing; both runs below have three.

| run | result |
| --- | --- |
| [`main` (124160c3) against itself](baseline-main-itself.md), quick, 3 pairs, 32 minutes | inconclusive; same predictions in the replay; noise floor 0.500. The browser's own words for `mixed-1000` differ between runs of one revision (3 sets in 9 runs), which is reported and not counted |
| [the commit before A11-1192 against `main`](baseline-a11-1192.md), quick, replay half, 3 pairs, 19 minutes | inconclusive; noise floor 0.357 |

**The known improvement, A11-1192, shows in the counts and not in a verdict.** Conversion makes 0.48 times the calls at 2,373 nodes (0.49 at 1,037), and the warm conversion's time ratio is 0.58 to 0.67. With a floor of 0.357 that is not past 1 minus the floor in every pair, so the tool says inconclusive. The words differ too (the `load` record of the mixed pages): `main` holds later fixes than that one.

## One run of each heavy case

Not paired, so no ratio and no verdict: a profile of `main`, Foresay with sweeps ([profile-single-runs.jsonl](profile-single-runs.jsonl)). The paired `--full` run was stopped after 60 minutes, a third of the way at most, and it writes its result only at its end: run heavy cases one at a time.

| case | nodes | event to prediction, median / p95 | last test to reports | peak memory | largest parts | lost events |
| --- | --- | --- | --- | --- | --- | --- |
| `focus-500` | 1,502 | 30 ms / 76 ms | **86 s** | 366 MB | speech 56 s, sweeps 16 s; deepest queue 1,430 | **152** (and 41 keys not heard) |
| `keys-1000` | 102 | 24 ms / 50 ms | 0.7 s | 241 MB | capture 8.3 s; 596 full reads fallen back to | 0 |
| `live-updates` | 11 | 8 ms / 14 ms | 0.6 s | 228 MB | capture 1.8 s | 0 |
| `workers-1` | 1,037 | 190 ms / 427 ms | 5.6 s | 326 MB | sweeps 47 s, speech 11 s | 0 |
| `workers-4` | 1,037 | 472 ms / 997 ms | 7.2 s | 729 MB | sweeps 58 s, speech 15 s | 0 |
| `reporting-1000` | | | 0.16 s in the reporter | 96 MB | | |

* `nodes-10000`: **did not finish** in its 420 s in that run, on the starved host. An earlier run finished it, and its result was lost with the stopped run.
* `large-then-small`: **did not finish** in about 11 minutes. In a first try the four tests passed in 14 s and the runtime was still busy more than a minute later.
* `nodes-100000`: **not run**. `mixed-2000` and `nodes-10000` have no paired browser figure.

## The targets

Nothing here was made faster, so none of the three is met or missed: 50% lower p95 on large pages, 30% lower peak memory, 50% lower end-of-suite drain. A11-1204 and A11-1205 are measured against them.

## What to take first

* **A11-1205, sweeps and the queue.** They are the drain: on `mixed-1000` a run ends 4.9 s after its last test with sweeps and 0.5 s without, and sweeps are 11 s of its parts against 1 s of conversion. Under 500 focus moves the queue reaches 1,430, events are lost and the run drains for 86 s.
* **A11-1204, the predictor on large pages.** It makes about 98% of a replay's calls. Conversion is 130 to 140 ms of a 200 ms median at 2,373 nodes. `matching.py` itself is under 0.5 s in every run above, so measure before indexing it.

## Rejected and left

* `sitecustomize.py` for the probe: the runtime's classes are in `__main__`, which it cannot reach. The three entry files of the private copy are wrapped instead, the plan's fallback.
* A comparison writes no partial result.
* One noise floor for every figure, as the plan says: one noisy figure widens it for all, and here it hides anything under 36 to 50%.
