# Foresay benchmark: inconclusive

Base `3c67f9e07d307de26b723f8052ad9f3a02725a8d` (f7bacb02adad), candidate `e640496e61b8bdf39cd0b26c9b40a23a327abc38` (ddd45ca4f00e).
AMD Ryzen 7 6800H with Radeon Vega Mobile Gfx, 16 cores, 30 GB, load at start [8.98, 9.15, 6.75]. Python 3.14.4, inputs recorded in Chromium 161.0.8219.4.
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
- 30% lower peak memory of the process tree: not affected (0 of 2 figures met it; ratios 0.986 to 0.998)
- 50% lower end-of-suite drain: not affected (0 of 2 figures met it; ratios 0.956 to 1.108)

## Times and memory

Noise floor, from the base against itself: 0.153. Memory: Pss of /proc/<pid>/smaps_rollup, every 50 ms, so a shorter spike is missed. A p95 is given from 20 samples. Cold is the first pass of a new process, warm a later one. A browser figure of Playwright overhead has the control as its base column. Browser figures named `sweeps` or `nosweeps` are Foresay with and without its sweeps. Processor time is that of the runtimes, page readers and sweepers; memory is Playwright's main process and those.

| figure | samples (base, candidate) | base median | base p95 | candidate median | candidate p95 | ratio | 95% interval | verdict |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| focus-workers-4 sweeps event to prediction, median, cold | 381, 484 | 4426.19 ms | 7088.55 ms | 3586.19 ms | 6020.84 ms | 0.829 | 0.745 to 0.933 | inconclusive |
| focus-workers-4 sweeps event to prediction, p95, cold | 381, 484 | 4426.19 ms | 7088.55 ms | 3586.19 ms | 6020.84 ms | 0.831 | 0.811 to 0.876 | inconclusive |
| focus-workers-4 sweeps event to prediction, median, warm | 1979, 1876 | 10989.15 ms | 16334.10 ms | 9329.44 ms | 14679.75 ms | 0.862 | 0.790 to 0.939 | inconclusive |
| focus-workers-4 sweeps event to prediction, p95, warm | 1979, 1876 | 10989.15 ms | 16334.10 ms | 9329.44 ms | 14679.75 ms | 0.803 | 0.473 to 0.850 | inconclusive |
| focus-workers-4 sweeps CPU per announcement | 5, 5 | 362.50 ms | - | 364.92 ms | - | 1.009 | 0.992 to 1.032 | inconclusive |
| focus-workers-4 sweeps peak memory of the process tree | 5, 5 | 798.5 MB | - | 797.3 MB | - | 0.998 | 0.983 to 1.033 | inconclusive |
| focus-workers-4 sweeps peak memory of Chromium | 5, 5 | 547.6 MB | - | 549.6 MB | - | 1.007 | 0.981 to 1.039 | not judged |
| focus-workers-4 sweeps Playwright wall time | 5, 5 | 60913.91 ms | - | 63491.52 ms | - | 1.025 | 0.999 to 1.052 | inconclusive |
| focus-workers-4 sweeps last test to finished reports | 5, 5 | 22500.00 ms | - | 25250.00 ms | - | 1.108 | 1.055 to 1.175 | inconclusive |
| focus-workers-4 sweeps last test to the last process gone | 5, 5 | 22552.20 ms | - | 25298.39 ms | - | 1.109 | 1.056 to 1.173 | inconclusive |
| focus-workers-4 sweeps browser transfer | 5, 5 | 42.3 MB | - | 43.6 MB | - | 1.019 | 0.975 to 1.048 | inconclusive |
| focus-workers-4 sweeps nodes sent to the runtime | 5, 5 | 11526 | - | 11533 | - | 1.003 | 0.974 to 1.008 | not judged |
| focus-workers-4 sweeps full reads fallen back to | 5, 5 | 48 | - | 50 | - | 1.021 | 0.911 to 1.064 | not judged |
| focus-workers-4 sweeps predictions with no event to time them from | 5, 5 | 8 | - | 8 | - | 1.000 | 1.000 to 1.000 | not judged |
| focus-workers-4 sweeps deepest queue | 5, 5 | 283 | - | 248 | - | 0.907 | 0.823 to 1.000 | not judged |
| focus-workers-4 sweeps arrival to handling | 9720, 9720 | 9076.32 ms | 14558.27 ms | 7560.33 ms | 12566.84 ms | 0.853 | 0.684 to 0.904 | not judged |
| focus-workers-4 sweeps part: capture | 5, 5 | 13776.00 ms | - | 13167.10 ms | - | 0.905 | 0.844 to 0.956 | not judged |
| focus-workers-4 sweeps part: conversion | 5, 5 | 14433.90 ms | - | 12580.40 ms | - | 0.872 | 0.830 to 0.925 | not judged |
| focus-workers-4 sweeps part: transport | 5, 5 | 346.09 ms | - | 345.81 ms | - | 0.975 | 0.798 to 1.179 | not judged |
| focus-workers-4 sweeps part: matching | 5, 5 | 13.26 ms | - | 9.85 ms | - | 0.823 | 0.271 to 1.319 | not judged |
| focus-workers-4 sweeps part: speech | 5, 5 | 68342.00 ms | - | 63494.00 ms | - | 0.917 | 0.896 to 1.005 | not judged |
| focus-workers-4 sweeps part: sweeps | 5, 5 | 121542.00 ms | - | 216386.00 ms | - | 1.786 | 1.626 to 1.901 | not judged |
| focus-workers-4 sweeps part: reporting | 5, 5 | 764.00 ms | - | 845.00 ms | - | 1.106 | 1.039 to 1.392 | not judged |
| focus-workers-4 sweeps Playwright overhead of the base (against the control) | 5, 5 | 32457.23 ms | - | 60913.91 ms | - | 1.863 | 1.805 to 1.969 | not judged |
| focus-workers-4 sweeps Playwright overhead of the candidate (against the control) | 5, 5 | 32457.23 ms | - | 63491.52 ms | - | 1.916 | 1.900 to 1.988 | not judged |
| focus-workers-4 nosweeps event to prediction, median, cold | 521, 512 | 3344.26 ms | 5645.90 ms | 3608.09 ms | 5875.72 ms | 1.043 | 0.844 to 1.448 | inconclusive |
| focus-workers-4 nosweeps event to prediction, p95, cold | 521, 512 | 3344.26 ms | 5645.90 ms | 3608.09 ms | 5875.72 ms | 1.031 | 1.009 to 1.156 | inconclusive |
| focus-workers-4 nosweeps event to prediction, median, warm | 1839, 1848 | 7588.78 ms | 10966.34 ms | 7689.07 ms | 10126.02 ms | 1.020 | 0.974 to 1.070 | inconclusive |
| focus-workers-4 nosweeps event to prediction, p95, warm | 1839, 1848 | 7588.78 ms | 10966.34 ms | 7689.07 ms | 10126.02 ms | 0.996 | 0.830 to 1.042 | inconclusive |
| focus-workers-4 nosweeps CPU per announcement | 5, 5 | 215.19 ms | - | 216.12 ms | - | 0.992 | 0.989 to 1.026 | inconclusive |
| focus-workers-4 nosweeps peak memory of the process tree | 5, 5 | 632.1 MB | - | 628.7 MB | - | 0.986 | 0.974 to 1.042 | inconclusive |
| focus-workers-4 nosweeps peak memory of Chromium | 5, 5 | 556.0 MB | - | 554.5 MB | - | 0.997 | 0.987 to 1.009 | not judged |
| focus-workers-4 nosweeps Playwright wall time | 5, 5 | 46171.91 ms | - | 45836.63 ms | - | 0.994 | 0.984 to 1.008 | inconclusive |
| focus-workers-4 nosweeps last test to finished reports | 5, 5 | 8452.00 ms | - | 8428.00 ms | - | 0.956 | 0.819 to 1.105 | inconclusive |
| focus-workers-4 nosweeps last test to the last process gone | 5, 5 | 8516.26 ms | - | 8501.58 ms | - | 0.952 | 0.820 to 1.101 | inconclusive |
| focus-workers-4 nosweeps browser transfer | 5, 5 | 44.5 MB | - | 44.9 MB | - | 0.992 | 0.979 to 1.038 | inconclusive |
| focus-workers-4 nosweeps nodes sent to the runtime | 5, 5 | 11604 | - | 11599 | - | 1.000 | 0.995 to 1.002 | not judged |
| focus-workers-4 nosweeps full reads fallen back to | 5, 5 | 52 | - | 53 | - | 1.000 | 0.930 to 1.080 | not judged |
| focus-workers-4 nosweeps predictions with no event to time them from | 5, 5 | 8 | - | 8 | - | 1.000 | 1.000 to 1.000 | not judged |
| focus-workers-4 nosweeps deepest queue | 5, 5 | 195 | - | 210 | - | 1.098 | 0.816 to 1.128 | not judged |
| focus-workers-4 nosweeps arrival to handling | 9720, 9720 | 5690.97 ms | 9383.03 ms | 5839.14 ms | 9042.05 ms | 0.992 | 0.948 to 1.111 | not judged |
| focus-workers-4 nosweeps part: capture | 5, 5 | 12458.60 ms | - | 13071.50 ms | - | 0.996 | 0.940 to 1.139 | not judged |
| focus-workers-4 nosweeps part: conversion | 5, 5 | 11094.40 ms | - | 11991.10 ms | - | 1.060 | 0.929 to 1.130 | not judged |
| focus-workers-4 nosweeps part: transport | 5, 5 | 309.53 ms | - | 298.08 ms | - | 1.005 | 0.841 to 1.072 | not judged |
| focus-workers-4 nosweeps part: matching | 5, 5 | 6.38 ms | - | 6.52 ms | - | 1.079 | 0.280 to 1.826 | not judged |
| focus-workers-4 nosweeps part: speech | 5, 5 | 55324.00 ms | - | 57525.00 ms | - | 0.994 | 0.985 to 1.041 | not judged |
| focus-workers-4 nosweeps part: sweeps | 5, 5 | 0.00 ms | - | 0.00 ms | - | 1.000 | 1.000 to 1.000 | not judged |
| focus-workers-4 nosweeps part: reporting | 5, 5 | 599.00 ms | - | 550.00 ms | - | 1.001 | 0.836 to 1.107 | not judged |
| focus-workers-4 nosweeps Playwright overhead of the base (against the control) | 5, 5 | 32457.23 ms | - | 46171.91 ms | - | 1.430 | 1.375 to 1.459 | not judged |
| focus-workers-4 nosweeps Playwright overhead of the candidate (against the control) | 5, 5 | 32457.23 ms | - | 45836.63 ms | - | 1.407 | 1.372 to 1.470 | not judged |
