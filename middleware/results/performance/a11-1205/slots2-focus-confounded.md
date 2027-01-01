# Foresay benchmark: inconclusive

Base `3c67f9e07d307de26b723f8052ad9f3a02725a8d` (f7bacb02adad), candidate `3496b11a84e152cf72b7dfec6733ca53d8f534a8` (d3c483f60d91).
AMD Ryzen 7 6800H with Radeon Vega Mobile Gfx, 16 cores, 30 GB, load at start [12.72, 13.65, 14.67]. Python 3.14.4, inputs recorded in Chromium 161.0.8219.4.
Same predictions as the base: **yes**. Agreement with NVDA: not measured.

## Differences in what was predicted

None.

## Could not be decided

None.

## Accessibility nodes, as counted

- focus-workers-4 (in the browser): 1024

## Pairs run

- focus-workers-4: 5

## Counts

| limit | case | stage | counted | from | to | ratio | at most | |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |

Calls do not show the cost of one large C call (a `json.dumps`, a comparison of dictionaries): the nodes and bytes handled are counted beside them.

## The targets, which are not limits

- 50% lower p95 latency on large pages: not measured
- 30% lower peak memory of the process tree: not affected (0 of 2 figures met it; ratios 1.005 to 1.005)
- 50% lower end-of-suite drain: not affected (0 of 2 figures met it; ratios 0.999 to 1.099)

## Times and memory

Noise floor, from the base against itself: 0.265. Memory: Pss of /proc/<pid>/smaps_rollup, every 50 ms, so a shorter spike is missed. A p95 is given from 20 samples. Cold is the first pass of a new process, warm a later one. A browser figure of Playwright overhead has the control as its base column. Browser figures named `sweeps` or `nosweeps` are Foresay with and without its sweeps. Processor time is that of the runtimes, page readers and sweepers; memory is Playwright's main process and those.

| figure | samples (base, candidate) | base median | base p95 | candidate median | candidate p95 | ratio | 95% interval | verdict |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| focus-workers-4 sweeps event to prediction, median, cold | 251, 275 | 5805.73 ms | 9847.15 ms | 5357.61 ms | 9689.56 ms | 0.893 | 0.762 to 1.016 | inconclusive |
| focus-workers-4 sweeps event to prediction, p95, cold | 251, 275 | 5805.73 ms | 9847.15 ms | 5357.61 ms | 9689.56 ms | 0.942 | 0.799 to 1.085 | inconclusive |
| focus-workers-4 sweeps event to prediction, median, warm | 2109, 2085 | 26287.45 ms | 37551.02 ms | 23851.01 ms | 38721.92 ms | 1.073 | 1.009 to 1.185 | inconclusive |
| focus-workers-4 sweeps event to prediction, p95, warm | 2109, 2085 | 26287.45 ms | 37551.02 ms | 23851.01 ms | 38721.92 ms | 1.046 | 0.965 to 1.067 | inconclusive |
| focus-workers-4 sweeps CPU per announcement | 5, 5 | 340.71 ms | - | 336.17 ms | - | 0.987 | 0.941 to 1.006 | inconclusive |
| focus-workers-4 sweeps peak memory of the process tree | 5, 5 | 783.3 MB | - | 801.4 MB | - | 1.005 | 0.999 to 1.074 | inconclusive |
| focus-workers-4 sweeps peak memory of Chromium | 5, 5 | 506.3 MB | - | 508.4 MB | - | 1.004 | 0.968 to 1.044 | not judged |
| focus-workers-4 sweeps Playwright wall time | 5, 5 | 107824.91 ms | - | 111238.05 ms | - | 1.033 | 1.024 to 1.112 | inconclusive |
| focus-workers-4 sweeps last test to finished reports | 5, 5 | 52833.00 ms | - | 59074.00 ms | - | 1.099 | 1.043 to 1.158 | inconclusive |
| focus-workers-4 sweeps last test to the last process gone | 5, 5 | 52909.59 ms | - | 59141.05 ms | - | 1.099 | 1.044 to 1.158 | inconclusive |
| focus-workers-4 sweeps browser transfer | 5, 5 | 41.8 MB | - | 38.4 MB | - | 0.943 | 0.909 to 1.077 | inconclusive |
| focus-workers-4 sweeps nodes sent to the runtime | 5, 5 | 11239 | - | 11309 | - | 1.001 | 0.991 to 1.084 | not judged |
| focus-workers-4 sweeps full reads fallen back to | 5, 5 | 50 | - | 45 | - | 0.909 | 0.865 to 1.100 | not judged |
| focus-workers-4 sweeps predictions with no event to time them from | 5, 5 | 8 | - | 8 | - | 1.000 | 1.000 to 1.000 | not judged |
| focus-workers-4 sweeps deepest queue | 5, 5 | 342 | - | 331 | - | 0.974 | 0.906 to 1.012 | not judged |
| focus-workers-4 sweeps arrival to handling | 9720, 9720 | 16691.57 ms | 34710.55 ms | 16282.26 ms | 35495.68 ms | 1.092 | 0.960 to 1.256 | not judged |
| focus-workers-4 sweeps part: capture | 5, 5 | 27720.90 ms | - | 27153.80 ms | - | 0.923 | 0.843 to 1.108 | not judged |
| focus-workers-4 sweeps part: conversion | 5, 5 | 30129.00 ms | - | 27078.00 ms | - | 0.865 | 0.840 to 1.158 | not judged |
| focus-workers-4 sweeps part: transport | 5, 5 | 530.62 ms | - | 441.54 ms | - | 1.000 | 0.634 to 1.367 | not judged |
| focus-workers-4 sweeps part: matching | 5, 5 | 17.10 ms | - | 13.60 ms | - | 1.381 | 0.606 to 7.406 | not judged |
| focus-workers-4 sweeps part: speech | 5, 5 | 140688.00 ms | - | 143359.00 ms | - | 1.019 | 0.966 to 1.111 | not judged |
| focus-workers-4 sweeps part: sweeps | 5, 5 | 266622.00 ms | - | 187647.00 ms | - | 0.737 | 0.704 to 0.824 | not judged |
| focus-workers-4 sweeps part: reporting | 5, 5 | 1441.00 ms | - | 1253.00 ms | - | 0.998 | 0.844 to 1.121 | not judged |
| focus-workers-4 sweeps Playwright overhead of the base (against the control) | 5, 5 | 32836.10 ms | - | 107824.91 ms | - | 3.133 | 1.978 to 3.330 | not judged |
| focus-workers-4 sweeps Playwright overhead of the candidate (against the control) | 5, 5 | 32836.10 ms | - | 111238.05 ms | - | 3.232 | 2.199 to 3.440 | not judged |
| focus-workers-4 nosweeps event to prediction, median, cold | 382, 372 | 4117.74 ms | 8765.97 ms | 4731.55 ms | 8827.66 ms | 1.079 | 0.793 to 1.334 | inconclusive |
| focus-workers-4 nosweeps event to prediction, p95, cold | 382, 372 | 4117.74 ms | 8765.97 ms | 4731.55 ms | 8827.66 ms | 1.027 | 0.935 to 1.225 | inconclusive |
| focus-workers-4 nosweeps event to prediction, median, warm | 1978, 1988 | 15298.06 ms | 26871.96 ms | 12934.88 ms | 26939.63 ms | 0.988 | 0.608 to 1.137 | inconclusive |
| focus-workers-4 nosweeps event to prediction, p95, warm | 1978, 1988 | 15298.06 ms | 26871.96 ms | 12934.88 ms | 26939.63 ms | 0.996 | 0.626 to 1.124 | inconclusive |
| focus-workers-4 nosweeps CPU per announcement | 5, 5 | 190.48 ms | - | 191.52 ms | - | 1.001 | 0.930 to 1.017 | inconclusive |
| focus-workers-4 nosweeps peak memory of the process tree | 5, 5 | 626.9 MB | - | 629.8 MB | - | 1.005 | 0.976 to 1.017 | inconclusive |
| focus-workers-4 nosweeps peak memory of Chromium | 5, 5 | 512.5 MB | - | 512.0 MB | - | 1.004 | 0.977 to 1.061 | not judged |
| focus-workers-4 nosweeps Playwright wall time | 5, 5 | 70882.44 ms | - | 58692.59 ms | - | 0.995 | 0.810 to 1.028 | inconclusive |
| focus-workers-4 nosweeps last test to finished reports | 5, 5 | 25162.00 ms | - | 13689.00 ms | - | 0.999 | 0.535 to 1.008 | inconclusive |
| focus-workers-4 nosweeps last test to the last process gone | 5, 5 | 25227.96 ms | - | 13745.03 ms | - | 0.999 | 0.536 to 1.008 | inconclusive |
| focus-workers-4 nosweeps browser transfer | 5, 5 | 42.3 MB | - | 39.2 MB | - | 0.925 | 0.908 to 1.040 | inconclusive |
| focus-workers-4 nosweeps nodes sent to the runtime | 5, 5 | 11314 | - | 11328 | - | 1.002 | 0.985 to 1.003 | not judged |
| focus-workers-4 nosweeps full reads fallen back to | 5, 5 | 50 | - | 44 | - | 0.942 | 0.855 to 1.073 | not judged |
| focus-workers-4 nosweeps predictions with no event to time them from | 5, 5 | 8 | - | 8 | - | 1.000 | 1.000 to 1.000 | not judged |
| focus-workers-4 nosweeps deepest queue | 5, 5 | 323 | - | 270 | - | 0.975 | 0.793 to 1.031 | not judged |
| focus-workers-4 nosweeps arrival to handling | 9720, 9720 | 11695.21 ms | 23982.49 ms | 10422.29 ms | 23479.48 ms | 1.044 | 0.596 to 1.063 | not judged |
| focus-workers-4 nosweeps part: capture | 5, 5 | 19440.70 ms | - | 18449.90 ms | - | 0.972 | 0.885 to 1.148 | not judged |
| focus-workers-4 nosweeps part: conversion | 5, 5 | 19962.20 ms | - | 18281.90 ms | - | 0.987 | 0.839 to 1.289 | not judged |
| focus-workers-4 nosweeps part: transport | 5, 5 | 430.65 ms | - | 340.44 ms | - | 0.736 | 0.683 to 1.217 | not judged |
| focus-workers-4 nosweeps part: matching | 5, 5 | 16.54 ms | - | 12.32 ms | - | 1.129 | 0.448 to 1.740 | not judged |
| focus-workers-4 nosweeps part: speech | 5, 5 | 107704.00 ms | - | 84514.00 ms | - | 0.984 | 0.774 to 1.112 | not judged |
| focus-workers-4 nosweeps part: sweeps | 5, 5 | 0.00 ms | - | 0.00 ms | - | 1.000 | 1.000 to 1.000 | not judged |
| focus-workers-4 nosweeps part: reporting | 5, 5 | 861.00 ms | - | 691.00 ms | - | 0.927 | 0.726 to 0.952 | not judged |
| focus-workers-4 nosweeps Playwright overhead of the base (against the control) | 5, 5 | 32836.10 ms | - | 70882.44 ms | - | 2.072 | 1.510 to 2.174 | not judged |
| focus-workers-4 nosweeps Playwright overhead of the candidate (against the control) | 5, 5 | 32836.10 ms | - | 58692.59 ms | - | 1.680 | 1.538 to 2.235 | not judged |
