# Foresay benchmark: something slower

Base `3c67f9e07d307de26b723f8052ad9f3a02725a8d` (f7bacb02adad), candidate `e640496e61b8bdf39cd0b26c9b40a23a327abc38` (ddd45ca4f00e).
AMD Ryzen 7 6800H with Radeon Vega Mobile Gfx, 16 cores, 30 GB, load at start [18.68, 17.7, 14.89]. Python 3.14.4, inputs recorded in Chromium 161.0.8219.4.
Same predictions as the base: **yes**. Agreement with NVDA: not measured.

## Differences in what was predicted

None.

## Could not be decided

None.

## Accessibility nodes, as counted

- keys-workers-4 (in the browser): 1026

## Pairs run

- keys-workers-4: 5

## Counts

| limit | case | stage | counted | from | to | ratio | at most | |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |

Calls do not show the cost of one large C call (a `json.dumps`, a comparison of dictionaries): the nodes and bytes handled are counted beside them.

## The targets, which are not limits

- 50% lower p95 latency on large pages: not measured
- 30% lower peak memory of the process tree: not affected (0 of 2 figures met it; ratios 0.998 to 1.019)
- 50% lower end-of-suite drain: missed (0 of 2 figures met it; ratios 0.952 to 2.331)

## Times and memory

Noise floor, from the base against itself: 0.629. Memory: Pss of /proc/<pid>/smaps_rollup, every 50 ms, so a shorter spike is missed. A p95 is given from 20 samples. Cold is the first pass of a new process, warm a later one. A browser figure of Playwright overhead has the control as its base column. Browser figures named `sweeps` or `nosweeps` are Foresay with and without its sweeps. Processor time is that of the runtimes, page readers and sweepers; memory is Playwright's main process and those.

| figure | samples (base, candidate) | base median | base p95 | candidate median | candidate p95 | ratio | 95% interval | verdict |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| keys-workers-4 sweeps event to prediction, median, cold | 3780, 3872 | 1507.89 ms | 2470.60 ms | 1133.43 ms | 2692.52 ms | 0.685 | 0.620 to 1.132 | inconclusive |
| keys-workers-4 sweeps event to prediction, p95, cold | 3780, 3872 | 1507.89 ms | 2470.60 ms | 1133.43 ms | 2692.52 ms | 0.714 | 0.678 to 1.110 | inconclusive |
| keys-workers-4 sweeps event to prediction, median, warm | 4260, 4168 | 1520.99 ms | 3304.40 ms | 1043.85 ms | 2926.99 ms | 0.688 | 0.603 to 0.874 | inconclusive |
| keys-workers-4 sweeps event to prediction, p95, warm | 4260, 4168 | 1520.99 ms | 3304.40 ms | 1043.85 ms | 2926.99 ms | 0.725 | 0.632 to 0.877 | inconclusive |
| keys-workers-4 sweeps CPU per announcement | 5, 5 | 61.86 ms | - | 64.75 ms | - | 1.048 | 1.023 to 1.067 | inconclusive |
| keys-workers-4 sweeps peak memory of the process tree | 5, 5 | 805.4 MB | - | 820.6 MB | - | 1.019 | 1.005 to 1.030 | inconclusive |
| keys-workers-4 sweeps peak memory of Chromium | 5, 5 | 524.7 MB | - | 531.7 MB | - | 1.010 | 0.994 to 1.015 | not judged |
| keys-workers-4 sweeps Playwright wall time | 5, 5 | 39541.27 ms | - | 43144.48 ms | - | 1.091 | 1.051 to 1.307 | inconclusive |
| keys-workers-4 sweeps last test to finished reports | 5, 5 | 3699.00 ms | - | 9433.00 ms | - | 2.331 | 1.874 to 2.790 | slower |
| keys-workers-4 sweeps last test to the last process gone | 5, 5 | 3759.92 ms | - | 9492.01 ms | - | 2.314 | 1.870 to 2.737 | slower |
| keys-workers-4 sweeps browser transfer | 5, 5 | 40.4 MB | - | 49.0 MB | - | 1.197 | 1.056 to 1.262 | inconclusive |
| keys-workers-4 sweeps nodes sent to the runtime | 5, 5 | 17364 | - | 16831 | - | 0.970 | 0.949 to 1.006 | not judged |
| keys-workers-4 sweeps full reads fallen back to | 5, 5 | 61 | - | 78 | - | 1.246 | 1.068 to 1.322 | not judged |
| keys-workers-4 sweeps predictions with no event to time them from | 5, 5 | 8 | - | 8 | - | 1.000 | 1.000 to 1.000 | not judged |
| keys-workers-4 sweeps deepest queue | 5, 5 | 29 | - | 23 | - | 0.793 | 0.667 to 0.923 | not judged |
| keys-workers-4 sweeps arrival to handling | 8236, 8236 | 38.05 ms | 797.88 ms | 2.67 ms | 605.76 ms | 0.040 | 0.027 to 0.442 | not judged |
| keys-workers-4 sweeps part: capture | 5, 5 | 13059.10 ms | - | 11228.50 ms | - | 0.900 | 0.836 to 1.109 | not judged |
| keys-workers-4 sweeps part: conversion | 5, 5 | 21134.10 ms | - | 16921.90 ms | - | 0.841 | 0.787 to 1.088 | not judged |
| keys-workers-4 sweeps part: transport | 5, 5 | 561.95 ms | - | 448.97 ms | - | 0.735 | 0.694 to 1.142 | not judged |
| keys-workers-4 sweeps part: matching | 5, 5 | 21.37 ms | - | 12.55 ms | - | 0.724 | 0.455 to 1.735 | not judged |
| keys-workers-4 sweeps part: speech | 5, 5 | 15057.00 ms | - | 10914.00 ms | - | 0.746 | 0.712 to 0.955 | not judged |
| keys-workers-4 sweeps part: sweeps | 5, 5 | 123915.00 ms | - | 132579.00 ms | - | 1.070 | 1.017 to 1.554 | not judged |
| keys-workers-4 sweeps part: reporting | 5, 5 | 726.00 ms | - | 736.00 ms | - | 1.024 | 0.850 to 1.051 | not judged |
| keys-workers-4 sweeps Playwright overhead of the base (against the control) | 5, 5 | 28458.98 ms | - | 39541.27 ms | - | 1.378 | 1.303 to 2.237 | not judged |
| keys-workers-4 sweeps Playwright overhead of the candidate (against the control) | 5, 5 | 28458.98 ms | - | 43144.48 ms | - | 1.516 | 1.449 to 2.923 | not judged |
| keys-workers-4 nosweeps event to prediction, median, cold | 3928, 4020 | 848.79 ms | 2295.99 ms | 825.99 ms | 1415.90 ms | 0.954 | 0.575 to 1.051 | inconclusive |
| keys-workers-4 nosweeps event to prediction, p95, cold | 3928, 4020 | 848.79 ms | 2295.99 ms | 825.99 ms | 1415.90 ms | 0.966 | 0.596 to 1.038 | inconclusive |
| keys-workers-4 nosweeps event to prediction, median, warm | 4112, 4020 | 850.63 ms | 2264.61 ms | 821.32 ms | 1432.42 ms | 0.978 | 0.625 to 1.031 | inconclusive |
| keys-workers-4 nosweeps event to prediction, p95, warm | 4112, 4020 | 850.63 ms | 2264.61 ms | 821.32 ms | 1432.42 ms | 0.986 | 0.664 to 1.043 | inconclusive |
| keys-workers-4 nosweeps CPU per announcement | 5, 5 | 21.92 ms | - | 21.73 ms | - | 0.996 | 0.907 to 1.017 | inconclusive |
| keys-workers-4 nosweeps peak memory of the process tree | 5, 5 | 638.3 MB | - | 638.2 MB | - | 0.998 | 0.991 to 1.029 | inconclusive |
| keys-workers-4 nosweeps peak memory of Chromium | 5, 5 | 536.5 MB | - | 535.6 MB | - | 0.999 | 0.990 to 1.005 | not judged |
| keys-workers-4 nosweeps Playwright wall time | 5, 5 | 33638.69 ms | - | 33605.24 ms | - | 0.990 | 0.742 to 1.011 | inconclusive |
| keys-workers-4 nosweeps last test to finished reports | 5, 5 | 789.00 ms | - | 837.00 ms | - | 0.952 | 0.869 to 1.086 | inconclusive |
| keys-workers-4 nosweeps last test to the last process gone | 5, 5 | 836.78 ms | - | 908.88 ms | - | 0.933 | 0.901 to 1.110 | inconclusive |
| keys-workers-4 nosweeps browser transfer | 5, 5 | 53.1 MB | - | 52.7 MB | - | 0.990 | 0.906 to 1.001 | inconclusive |
| keys-workers-4 nosweeps nodes sent to the runtime | 5, 5 | 17912 | - | 17911 | - | 1.000 | 0.944 to 1.060 | not judged |
| keys-workers-4 nosweeps full reads fallen back to | 5, 5 | 86 | - | 86 | - | 0.988 | 0.906 to 1.012 | not judged |
| keys-workers-4 nosweeps predictions with no event to time them from | 5, 5 | 8 | - | 8 | - | 1.000 | 1.000 to 1.000 | not judged |
| keys-workers-4 nosweeps deepest queue | 5, 5 | 18 | - | 18 | - | 1.000 | 0.880 to 1.200 | not judged |
| keys-workers-4 nosweeps arrival to handling | 8236, 8236 | 1.57 ms | 473.57 ms | 0.98 ms | 330.34 ms | 0.835 | 0.227 to 1.162 | not judged |
| keys-workers-4 nosweeps part: capture | 5, 5 | 10243.00 ms | - | 10722.60 ms | - | 1.036 | 0.504 to 1.049 | not judged |
| keys-workers-4 nosweeps part: conversion | 5, 5 | 15113.60 ms | - | 15605.90 ms | - | 0.987 | 0.499 to 1.064 | not judged |
| keys-workers-4 nosweeps part: transport | 5, 5 | 366.52 ms | - | 390.03 ms | - | 1.023 | 0.456 to 1.116 | not judged |
| keys-workers-4 nosweeps part: matching | 5, 5 | 6.17 ms | - | 6.30 ms | - | 0.963 | 0.254 to 1.037 | not judged |
| keys-workers-4 nosweeps part: speech | 5, 5 | 9692.00 ms | - | 10383.00 ms | - | 1.025 | 0.498 to 1.122 | not judged |
| keys-workers-4 nosweeps part: sweeps | 5, 5 | 0.00 ms | - | 0.00 ms | - | 1.000 | 1.000 to 1.000 | not judged |
| keys-workers-4 nosweeps part: reporting | 5, 5 | 438.00 ms | - | 485.00 ms | - | 0.959 | 0.808 to 1.107 | not judged |
| keys-workers-4 nosweeps Playwright overhead of the base (against the control) | 5, 5 | 28458.98 ms | - | 33638.69 ms | - | 1.184 | 1.086 to 1.698 | not judged |
| keys-workers-4 nosweeps Playwright overhead of the candidate (against the control) | 5, 5 | 28458.98 ms | - | 33605.24 ms | - | 1.193 | 1.099 to 1.260 | not judged |
