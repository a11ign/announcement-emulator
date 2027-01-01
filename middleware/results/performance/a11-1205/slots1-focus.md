# Foresay benchmark: inconclusive

Base `3c67f9e07d307de26b723f8052ad9f3a02725a8d` (f7bacb02adad), candidate `c618c86169fc2758ccdae7fd6d0251f9afd7f30a` (02581fc9b770).
AMD Ryzen 7 6800H with Radeon Vega Mobile Gfx, 16 cores, 30 GB, load at start [25.66, 19.9, 16.51]. Python 3.14.4, inputs recorded in Chromium 161.0.8219.4.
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
- 30% lower peak memory of the process tree: not affected (0 of 2 figures met it; ratios 0.997 to 1.000)
- 50% lower end-of-suite drain: not affected (0 of 2 figures met it; ratios 1.124 to 1.237)

## Times and memory

Noise floor, from the base against itself: 1.010. Memory: Pss of /proc/<pid>/smaps_rollup, every 50 ms, so a shorter spike is missed. A p95 is given from 20 samples. Cold is the first pass of a new process, warm a later one. A browser figure of Playwright overhead has the control as its base column. Browser figures named `sweeps` or `nosweeps` are Foresay with and without its sweeps. Processor time is that of the runtimes, page readers and sweepers; memory is Playwright's main process and those.

| figure | samples (base, candidate) | base median | base p95 | candidate median | candidate p95 | ratio | 95% interval | verdict |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| focus-workers-4 sweeps event to prediction, median, cold | 287, 424 | 4351.80 ms | 8247.99 ms | 3825.75 ms | 6524.56 ms | 0.947 | 0.752 to 0.965 | inconclusive |
| focus-workers-4 sweeps event to prediction, p95, cold | 287, 424 | 4351.80 ms | 8247.99 ms | 3825.75 ms | 6524.56 ms | 0.847 | 0.642 to 0.874 | inconclusive |
| focus-workers-4 sweeps event to prediction, median, warm | 2073, 1936 | 17071.26 ms | 35466.67 ms | 12453.34 ms | 24045.40 ms | 0.877 | 0.339 to 1.047 | inconclusive |
| focus-workers-4 sweeps event to prediction, p95, warm | 2073, 1936 | 17071.26 ms | 35466.67 ms | 12453.34 ms | 24045.40 ms | 0.930 | 0.555 to 1.008 | inconclusive |
| focus-workers-4 sweeps CPU per announcement | 5, 5 | 341.58 ms | - | 343.88 ms | - | 1.026 | 0.971 to 1.093 | inconclusive |
| focus-workers-4 sweeps peak memory of the process tree | 5, 5 | 788.3 MB | - | 783.3 MB | - | 0.997 | 0.979 to 1.067 | inconclusive |
| focus-workers-4 sweeps peak memory of Chromium | 5, 5 | 505.0 MB | - | 522.9 MB | - | 0.998 | 0.913 to 1.160 | not judged |
| focus-workers-4 sweeps Playwright wall time | 5, 5 | 79975.57 ms | - | 74888.10 ms | - | 1.090 | 0.714 to 1.240 | inconclusive |
| focus-workers-4 sweeps last test to finished reports | 5, 5 | 35546.00 ms | - | 35585.00 ms | - | 1.237 | 0.590 to 1.727 | inconclusive |
| focus-workers-4 sweeps last test to the last process gone | 5, 5 | 35612.20 ms | - | 35645.69 ms | - | 1.236 | 0.591 to 1.723 | inconclusive |
| focus-workers-4 sweeps browser transfer | 5, 5 | 40.2 MB | - | 43.6 MB | - | 1.082 | 0.983 to 1.106 | inconclusive |
| focus-workers-4 sweeps nodes sent to the runtime | 5, 5 | 11427 | - | 11531 | - | 1.010 | 0.973 to 1.027 | not judged |
| focus-workers-4 sweeps full reads fallen back to | 5, 5 | 45 | - | 52 | - | 1.083 | 0.963 to 1.182 | not judged |
| focus-workers-4 sweeps predictions with no event to time them from | 5, 5 | 8 | - | 8 | - | 1.000 | 1.000 to 1.000 | not judged |
| focus-workers-4 sweeps deepest queue | 5, 5 | 335 | - | 278 | - | 0.863 | 0.737 to 0.878 | not judged |
| focus-workers-4 sweeps arrival to handling | 9720, 9720 | 12801.73 ms | 30010.19 ms | 9450.79 ms | 19994.76 ms | 0.728 | 0.294 to 1.009 | not judged |
| focus-workers-4 sweeps part: capture | 5, 5 | 18434.50 ms | - | 13764.80 ms | - | 0.893 | 0.529 to 1.021 | not judged |
| focus-workers-4 sweeps part: conversion | 5, 5 | 21032.20 ms | - | 13424.80 ms | - | 0.911 | 0.465 to 0.978 | not judged |
| focus-workers-4 sweeps part: transport | 5, 5 | 443.82 ms | - | 324.13 ms | - | 0.755 | 0.728 to 0.949 | not judged |
| focus-workers-4 sweeps part: matching | 5, 5 | 18.18 ms | - | 19.46 ms | - | 1.282 | 0.170 to 2.297 | not judged |
| focus-workers-4 sweeps part: speech | 5, 5 | 97325.00 ms | - | 73161.00 ms | - | 1.030 | 0.556 to 1.078 | not judged |
| focus-workers-4 sweeps part: sweeps | 5, 5 | 177940.00 ms | - | 92675.00 ms | - | 0.661 | 0.364 to 0.701 | not judged |
| focus-workers-4 sweeps part: reporting | 5, 5 | 858.00 ms | - | 992.00 ms | - | 1.124 | 0.575 to 1.448 | not judged |
| focus-workers-4 sweeps Playwright overhead of the base (against the control) | 5, 5 | 33459.87 ms | - | 79975.57 ms | - | 2.322 | 1.799 to 2.994 | not judged |
| focus-workers-4 sweeps Playwright overhead of the candidate (against the control) | 5, 5 | 33459.87 ms | - | 74888.10 ms | - | 2.245 | 1.961 to 2.543 | not judged |
| focus-workers-4 nosweeps event to prediction, median, cold | 527, 488 | 3513.32 ms | 6353.42 ms | 3884.51 ms | 6352.17 ms | 1.015 | 0.842 to 1.467 | inconclusive |
| focus-workers-4 nosweeps event to prediction, p95, cold | 527, 488 | 3513.32 ms | 6353.42 ms | 3884.51 ms | 6352.17 ms | 0.995 | 0.924 to 1.234 | inconclusive |
| focus-workers-4 nosweeps event to prediction, median, warm | 1833, 1872 | 8433.96 ms | 14640.40 ms | 8651.85 ms | 18279.43 ms | 1.015 | 0.902 to 1.237 | inconclusive |
| focus-workers-4 nosweeps event to prediction, p95, warm | 1833, 1872 | 8433.96 ms | 14640.40 ms | 8651.85 ms | 18279.43 ms | 1.156 | 0.980 to 1.230 | inconclusive |
| focus-workers-4 nosweeps CPU per announcement | 5, 5 | 216.21 ms | - | 211.88 ms | - | 0.978 | 0.857 to 1.006 | inconclusive |
| focus-workers-4 nosweeps peak memory of the process tree | 5, 5 | 624.4 MB | - | 634.1 MB | - | 1.000 | 0.974 to 1.028 | inconclusive |
| focus-workers-4 nosweeps peak memory of Chromium | 5, 5 | 536.3 MB | - | 509.4 MB | - | 0.991 | 0.888 to 1.006 | not judged |
| focus-workers-4 nosweeps Playwright wall time | 5, 5 | 49615.34 ms | - | 48034.10 ms | - | 1.036 | 0.968 to 1.099 | inconclusive |
| focus-workers-4 nosweeps last test to finished reports | 5, 5 | 9785.00 ms | - | 9702.00 ms | - | 1.124 | 0.924 to 1.286 | inconclusive |
| focus-workers-4 nosweeps last test to the last process gone | 5, 5 | 9825.66 ms | - | 9766.49 ms | - | 1.125 | 0.927 to 1.283 | inconclusive |
| focus-workers-4 nosweeps browser transfer | 5, 5 | 44.8 MB | - | 44.3 MB | - | 0.974 | 0.904 to 1.038 | inconclusive |
| focus-workers-4 nosweeps nodes sent to the runtime | 5, 5 | 11575 | - | 11504 | - | 0.999 | 0.978 to 1.003 | not judged |
| focus-workers-4 nosweeps full reads fallen back to | 5, 5 | 52 | - | 51 | - | 0.962 | 0.906 to 1.100 | not judged |
| focus-workers-4 nosweeps predictions with no event to time them from | 5, 5 | 8 | - | 8 | - | 1.000 | 1.000 to 1.000 | not judged |
| focus-workers-4 nosweeps deepest queue | 5, 5 | 205 | - | 244 | - | 1.028 | 0.946 to 1.327 | not judged |
| focus-workers-4 nosweeps arrival to handling | 9720, 9720 | 6417.62 ms | 13077.08 ms | 6765.95 ms | 14161.47 ms | 1.064 | 0.829 to 1.391 | not judged |
| focus-workers-4 nosweeps part: capture | 5, 5 | 12794.20 ms | - | 14608.30 ms | - | 1.002 | 0.978 to 1.172 | not judged |
| focus-workers-4 nosweeps part: conversion | 5, 5 | 11417.10 ms | - | 12025.70 ms | - | 1.028 | 0.963 to 1.360 | not judged |
| focus-workers-4 nosweeps part: transport | 5, 5 | 324.97 ms | - | 308.92 ms | - | 0.979 | 0.893 to 1.344 | not judged |
| focus-workers-4 nosweeps part: matching | 5, 5 | 9.19 ms | - | 14.02 ms | - | 1.217 | 0.752 to 2.442 | not judged |
| focus-workers-4 nosweeps part: speech | 5, 5 | 61554.00 ms | - | 60286.00 ms | - | 0.983 | 0.930 to 1.245 | not judged |
| focus-workers-4 nosweeps part: sweeps | 5, 5 | 0.00 ms | - | 0.00 ms | - | 1.000 | 1.000 to 1.000 | not judged |
| focus-workers-4 nosweeps part: reporting | 5, 5 | 605.00 ms | - | 633.00 ms | - | 0.968 | 0.833 to 1.120 | not judged |
| focus-workers-4 nosweeps Playwright overhead of the base (against the control) | 5, 5 | 33459.87 ms | - | 49615.34 ms | - | 1.441 | 1.360 to 1.649 | not judged |
| focus-workers-4 nosweeps Playwright overhead of the candidate (against the control) | 5, 5 | 33459.87 ms | - | 48034.10 ms | - | 1.408 | 1.348 to 1.761 | not judged |
