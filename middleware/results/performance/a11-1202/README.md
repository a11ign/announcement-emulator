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

The browser half, the heavy cases (`--full`), the manual workflow, `propose.py`, the baseline of `main` and the page for operators are step 2. No speed was changed here.
