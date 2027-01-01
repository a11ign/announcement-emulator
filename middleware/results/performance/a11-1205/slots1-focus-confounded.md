# Foresay benchmark: inconclusive

Base `3c67f9e07d307de26b723f8052ad9f3a02725a8d` (f7bacb02adad), candidate `f44c4a5c0fb0dfb2b12219b3f280aa3353d26432` (6000b03a4a55).
AMD Ryzen 7 6800H with Radeon Vega Mobile Gfx, 16 cores, 30 GB, load at start [13.85, 13.83, 13.86]. Python 3.14.4, inputs recorded in Chromium 161.0.8219.4.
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
- 30% lower peak memory of the process tree: not affected (0 of 2 figures met it; ratios 0.988 to 0.998)
- 50% lower end-of-suite drain: not affected (0 of 2 figures met it; ratios 0.986 to 1.225)

## Times and memory

Noise floor, from the base against itself: 0.385. Memory: Pss of /proc/<pid>/smaps_rollup, every 50 ms, so a shorter spike is missed. A p95 is given from 20 samples. Cold is the first pass of a new process, warm a later one. A browser figure of Playwright overhead has the control as its base column. Browser figures named `sweeps` or `nosweeps` are Foresay with and without its sweeps. Processor time is that of the runtimes, page readers and sweepers; memory is Playwright's main process and those.

| figure | samples (base, candidate) | base median | base p95 | candidate median | candidate p95 | ratio | 95% interval | verdict |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| focus-workers-4 sweeps event to prediction, median, cold | 378, 467 | 4374.69 ms | 6889.94 ms | 3809.07 ms | 6069.76 ms | 0.849 | 0.835 to 0.962 | inconclusive |
| focus-workers-4 sweeps event to prediction, p95, cold | 378, 467 | 4374.69 ms | 6889.94 ms | 3809.07 ms | 6069.76 ms | 0.888 | 0.848 to 0.910 | inconclusive |
| focus-workers-4 sweeps event to prediction, median, warm | 1982, 1893 | 10806.65 ms | 16750.59 ms | 10291.80 ms | 16094.72 ms | 0.907 | 0.867 to 1.069 | inconclusive |
| focus-workers-4 sweeps event to prediction, p95, warm | 1982, 1893 | 10806.65 ms | 16750.59 ms | 10291.80 ms | 16094.72 ms | 0.938 | 0.920 to 1.150 | inconclusive |
| focus-workers-4 sweeps CPU per announcement | 5, 5 | 358.90 ms | - | 352.04 ms | - | 0.981 | 0.948 to 1.017 | inconclusive |
| focus-workers-4 sweeps peak memory of the process tree | 5, 5 | 796.5 MB | - | 786.7 MB | - | 0.988 | 0.982 to 1.023 | inconclusive |
| focus-workers-4 sweeps peak memory of Chromium | 5, 5 | 555.3 MB | - | 549.5 MB | - | 1.003 | 0.981 to 1.016 | not judged |
| focus-workers-4 sweeps Playwright wall time | 5, 5 | 59972.75 ms | - | 65189.10 ms | - | 1.067 | 1.035 to 1.127 | inconclusive |
| focus-workers-4 sweeps last test to finished reports | 5, 5 | 21730.00 ms | - | 27429.00 ms | - | 1.225 | 1.173 to 1.354 | inconclusive |
| focus-workers-4 sweeps last test to the last process gone | 5, 5 | 21758.70 ms | - | 27480.13 ms | - | 1.224 | 1.171 to 1.353 | inconclusive |
| focus-workers-4 sweeps browser transfer | 5, 5 | 43.3 MB | - | 44.6 MB | - | 1.017 | 0.994 to 1.042 | inconclusive |
| focus-workers-4 sweeps nodes sent to the runtime | 5, 5 | 11520 | - | 11533 | - | 1.003 | 0.999 to 1.011 | not judged |
| focus-workers-4 sweeps full reads fallen back to | 5, 5 | 50 | - | 52 | - | 1.000 | 0.980 to 1.080 | not judged |
| focus-workers-4 sweeps predictions with no event to time them from | 5, 5 | 8 | - | 8 | - | 1.000 | 1.000 to 1.000 | not judged |
| focus-workers-4 sweeps deepest queue | 5, 5 | 282 | - | 271 | - | 0.971 | 0.828 to 1.054 | not judged |
| focus-workers-4 sweeps arrival to handling | 9720, 9720 | 8983.62 ms | 14062.63 ms | 8246.34 ms | 14884.68 ms | 0.885 | 0.811 to 1.031 | not judged |
| focus-workers-4 sweeps part: capture | 5, 5 | 13695.90 ms | - | 13219.00 ms | - | 0.965 | 0.877 to 0.988 | not judged |
| focus-workers-4 sweeps part: conversion | 5, 5 | 13952.90 ms | - | 12506.00 ms | - | 0.875 | 0.821 to 0.967 | not judged |
| focus-workers-4 sweeps part: transport | 5, 5 | 360.77 ms | - | 332.30 ms | - | 0.903 | 0.766 to 1.174 | not judged |
| focus-workers-4 sweeps part: matching | 5, 5 | 6.97 ms | - | 8.46 ms | - | 1.213 | 0.199 to 1.846 | not judged |
| focus-workers-4 sweeps part: speech | 5, 5 | 64537.00 ms | - | 67689.00 ms | - | 1.044 | 0.954 to 1.053 | not judged |
| focus-workers-4 sweeps part: sweeps | 5, 5 | 116471.00 ms | - | 83567.00 ms | - | 0.719 | 0.703 to 0.725 | not judged |
| focus-workers-4 sweeps part: reporting | 5, 5 | 762.00 ms | - | 780.00 ms | - | 0.891 | 0.832 to 1.556 | not judged |
| focus-workers-4 sweeps Playwright overhead of the base (against the control) | 5, 5 | 32173.98 ms | - | 59972.75 ms | - | 1.844 | 1.834 to 1.973 | not judged |
| focus-workers-4 sweeps Playwright overhead of the candidate (against the control) | 5, 5 | 32173.98 ms | - | 65189.10 ms | - | 2.043 | 1.950 to 2.079 | not judged |
| focus-workers-4 nosweeps event to prediction, median, cold | 522, 525 | 3660.33 ms | 6509.52 ms | 3445.10 ms | 5565.24 ms | 0.967 | 0.672 to 1.130 | inconclusive |
| focus-workers-4 nosweeps event to prediction, p95, cold | 522, 525 | 3660.33 ms | 6509.52 ms | 3445.10 ms | 5565.24 ms | 0.948 | 0.805 to 1.014 | inconclusive |
| focus-workers-4 nosweeps event to prediction, median, warm | 1838, 1835 | 7617.43 ms | 9949.94 ms | 7639.53 ms | 10335.89 ms | 0.965 | 0.901 to 1.131 | inconclusive |
| focus-workers-4 nosweeps event to prediction, p95, warm | 1838, 1835 | 7617.43 ms | 9949.94 ms | 7639.53 ms | 10335.89 ms | 1.040 | 0.929 to 1.094 | inconclusive |
| focus-workers-4 nosweeps CPU per announcement | 5, 5 | 212.33 ms | - | 214.38 ms | - | 1.005 | 0.976 to 1.036 | inconclusive |
| focus-workers-4 nosweeps peak memory of the process tree | 5, 5 | 632.0 MB | - | 630.5 MB | - | 0.998 | 0.967 to 1.021 | inconclusive |
| focus-workers-4 nosweeps peak memory of Chromium | 5, 5 | 552.2 MB | - | 555.5 MB | - | 1.013 | 1.006 to 1.044 | not judged |
| focus-workers-4 nosweeps Playwright wall time | 5, 5 | 45353.91 ms | - | 45153.45 ms | - | 0.996 | 0.893 to 1.023 | inconclusive |
| focus-workers-4 nosweeps last test to finished reports | 5, 5 | 8425.00 ms | - | 8189.00 ms | - | 0.986 | 0.968 to 1.042 | inconclusive |
| focus-workers-4 nosweeps last test to the last process gone | 5, 5 | 8468.13 ms | - | 8231.58 ms | - | 0.986 | 0.962 to 1.044 | inconclusive |
| focus-workers-4 nosweeps browser transfer | 5, 5 | 44.1 MB | - | 45.2 MB | - | 1.019 | 0.969 to 1.055 | inconclusive |
| focus-workers-4 nosweeps nodes sent to the runtime | 5, 5 | 11618 | - | 11621 | - | 1.001 | 0.999 to 1.005 | not judged |
| focus-workers-4 nosweeps full reads fallen back to | 5, 5 | 52 | - | 53 | - | 1.038 | 0.942 to 1.060 | not judged |
| focus-workers-4 nosweeps predictions with no event to time them from | 5, 5 | 8 | - | 8 | - | 1.000 | 1.000 to 1.000 | not judged |
| focus-workers-4 nosweeps deepest queue | 5, 5 | 206 | - | 213 | - | 1.005 | 0.826 to 1.099 | not judged |
| focus-workers-4 nosweeps arrival to handling | 9720, 9720 | 5908.83 ms | 9170.66 ms | 5765.56 ms | 9282.81 ms | 0.976 | 0.807 to 1.248 | not judged |
| focus-workers-4 nosweeps part: capture | 5, 5 | 12799.00 ms | - | 13066.10 ms | - | 1.010 | 0.810 to 1.053 | not judged |
| focus-workers-4 nosweeps part: conversion | 5, 5 | 11025.00 ms | - | 11530.20 ms | - | 1.010 | 0.903 to 1.104 | not judged |
| focus-workers-4 nosweeps part: transport | 5, 5 | 307.06 ms | - | 271.59 ms | - | 0.946 | 0.770 to 1.107 | not judged |
| focus-workers-4 nosweeps part: matching | 5, 5 | 9.42 ms | - | 8.64 ms | - | 1.290 | 0.491 to 2.192 | not judged |
| focus-workers-4 nosweeps part: speech | 5, 5 | 56067.00 ms | - | 53908.00 ms | - | 0.996 | 0.890 to 1.048 | not judged |
| focus-workers-4 nosweeps part: sweeps | 5, 5 | 0.00 ms | - | 0.00 ms | - | 1.000 | 1.000 to 1.000 | not judged |
| focus-workers-4 nosweeps part: reporting | 5, 5 | 565.00 ms | - | 536.00 ms | - | 0.990 | 0.745 to 1.034 | not judged |
| focus-workers-4 nosweeps Playwright overhead of the base (against the control) | 5, 5 | 32173.98 ms | - | 45353.91 ms | - | 1.408 | 1.380 to 1.566 | not judged |
| focus-workers-4 nosweeps Playwright overhead of the candidate (against the control) | 5, 5 | 32173.98 ms | - | 45153.45 ms | - | 1.398 | 1.380 to 1.475 | not judged |
