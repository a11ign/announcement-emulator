# Foresay benchmark: inconclusive

Base `124160c3686aec3578e1e195ed96e1d647cfca09` (9f2c7cc22191), candidate `124160c3686aec3578e1e195ed96e1d647cfca09` (9f2c7cc22191).
AMD Ryzen 7 6800H with Radeon Vega Mobile Gfx, 16 cores, 30 GB, load at start [4.71, 5.38, 5.19]. Python 3.14.4, inputs recorded in Chromium 161.0.8219.4.
Same predictions as the base: **yes**. Agreement with NVDA: not measured.

## Differences in what was predicted

None.

## Could not be decided

None.

## Live predictions that vary between runs of the base

- mixed-1000 sweeps: the base's own 9 runs gave 3 different predictions
- mixed-1000 nosweeps: the base's own 9 runs gave 2 different predictions

## Accessibility nodes, as counted

- form-100: 103
- mixed-1000: 1037
- mixed-2000: 2373
- form-100 (in the browser): 103
- mixed-1000 (in the browser): 1037

## Pairs run

- form-100: 3
- mixed-1000: 3
- mixed-2000: 3

## Counts

| limit | case | stage | counted | from | to | ratio | at most | |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| base | form-100 | conversion | calls | 32977 | 32977 | 1.0 | 1.25 |  |
| base | form-100 | conversion | nodes | 103 | 103 | 1.0 | 1.25 |  |
| base | form-100 | transport | calls | 161 | 161 | 1.0 | 1.25 |  |
| base | form-100 | transport | nodes | 103 | 103 | 1.0 | 1.25 |  |
| base | form-100 | transport | bytes | 60831 | 60831 | 1.0 | 1.25 |  |
| base | form-100 | replay | calls | 2066607 | 2066607 | 1.0 | 1.25 |  |
| base | mixed-1000 | conversion | calls | 340540 | 340540 | 1.0 | 1.25 |  |
| base | mixed-1000 | conversion | nodes | 1037 | 1037 | 1.0 | 1.25 |  |
| base | mixed-1000 | transport | calls | 1118 | 1118 | 1.0 | 1.25 |  |
| base | mixed-1000 | transport | nodes | 1037 | 1037 | 1.0 | 1.25 |  |
| base | mixed-1000 | transport | bytes | 670608 | 670608 | 1.0 | 1.25 |  |
| base | mixed-1000 | replay | calls | 18798934 | 18798934 | 1.0 | 1.25 |  |
| base | mixed-2000 | conversion | calls | 776453 | 776453 | 1.0 | 1.25 |  |
| base | mixed-2000 | conversion | nodes | 2373 | 2373 | 1.0 | 1.25 |  |
| base | mixed-2000 | transport | calls | 2477 | 2477 | 1.0 | 1.25 |  |
| base | mixed-2000 | transport | nodes | 2373 | 2373 | 1.0 | 1.25 |  |
| base | mixed-2000 | transport | bytes | 1549338 | 1549338 | 1.0 | 1.25 |  |
| base | mixed-2000 | replay | calls | 29673520 | 29673520 | 1.0 | 1.25 |  |
| growth | mixed-2000 | conversion | calls | 340540 | 776453 | 2.28 | 2.5 |  |
| growth | mixed-2000 | conversion | nodes | 1037 | 2373 | 2.288 | 2.5 |  |
| growth | mixed-2000 | transport | calls | 1118 | 2477 | 2.216 | 2.5 |  |
| growth | mixed-2000 | transport | nodes | 1037 | 2373 | 2.288 | 2.5 |  |
| growth | mixed-2000 | transport | bytes | 670608 | 1549338 | 2.31 | 2.5 |  |
| growth | mixed-2000 | replay | calls | 18798934 | 29673520 | 1.578 | 2.5 |  |

Calls do not show the cost of one large C call (a `json.dumps`, a comparison of dictionaries): the nodes and bytes handled are counted beside them.

## The targets, which are not limits

- 50% lower p95 latency on large pages: not affected (0 of 2 figures met it; ratios 1.010 to 1.083)
- 30% lower peak memory of the process tree: not affected (0 of 7 figures met it; ratios 0.989 to 1.017)
- 50% lower end-of-suite drain: not affected (0 of 4 figures met it; ratios 0.971 to 1.067)

## Times and memory

Noise floor, from the base against itself: 0.500. Memory: Pss of /proc/<pid>/smaps_rollup, every 50 ms, so a shorter spike is missed. A p95 is given from 20 samples. Cold is the first pass of a new process, warm a later one. A browser figure of Playwright overhead has the control as its base column. Browser figures named `sweeps` or `nosweeps` are Foresay with and without its sweeps. Processor time is that of the runtimes, page readers and sweepers; memory is Playwright's main process and those.

| figure | samples (base, candidate) | base median | base p95 | candidate median | candidate p95 | ratio | 95% interval | verdict |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| form-100 conversion, cold | 3, 3 | 5.87 ms | - | 5.98 ms | - | 1.024 | 1.005 to 1.497 | inconclusive |
| form-100 conversion, warm | 15, 15 | 4.78 ms | - | 4.72 ms | - | 0.984 | 0.952 to 1.000 | not judged |
| form-100 transport, cold | 3, 3 | 2.54 ms | - | 1.83 ms | - | 0.720 | 0.438 to 1.281 | not judged |
| form-100 transport, warm | 15, 15 | 1.33 ms | - | 1.34 ms | - | 1.001 | 0.980 to 1.025 | not judged |
| form-100 replay, cold | 3, 3 | 1185.69 ms | - | 1258.95 ms | - | 1.010 | 0.999 to 1.115 | inconclusive |
| form-100 replay, warm | 3, 3 | 1117.32 ms | - | 1085.89 ms | - | 0.987 | 0.968 to 1.039 | inconclusive |
| form-100 replay event to prediction, median, cold | 57, 57 | 8.09 ms | 23.10 ms | 8.47 ms | 22.75 ms | 1.017 | 0.977 to 1.064 | inconclusive |
| form-100 replay event to prediction, median, warm | 57, 57 | 8.22 ms | 9.37 ms | 8.20 ms | 9.73 ms | 0.995 | 0.985 to 1.018 | inconclusive |
| form-100 replay CPU per announcement, cold | 3, 3 | 82.63 ms | - | 83.68 ms | - | 1.000 | 0.952 to 1.108 | inconclusive |
| form-100 replay CPU per announcement, warm | 3, 3 | 61.05 ms | - | 63.16 ms | - | 1.000 | 0.991 to 1.034 | inconclusive |
| form-100 peak memory of the process tree | 3, 3 | 88.4 MB | - | 88.1 MB | - | 1.000 | 0.991 to 1.008 | inconclusive |
| mixed-1000 conversion, cold | 3, 3 | 56.44 ms | - | 63.88 ms | - | 1.137 | 1.094 to 1.210 | inconclusive |
| mixed-1000 conversion, warm | 15, 15 | 55.55 ms | - | 57.03 ms | - | 1.027 | 0.956 to 1.076 | inconclusive |
| mixed-1000 transport, cold | 3, 3 | 18.60 ms | - | 18.26 ms | - | 0.982 | 0.802 to 1.216 | inconclusive |
| mixed-1000 transport, warm | 15, 15 | 18.84 ms | - | 17.50 ms | - | 0.968 | 0.782 to 1.166 | inconclusive |
| mixed-1000 replay, cold | 3, 3 | 7522.97 ms | - | 7182.21 ms | - | 1.023 | 0.940 to 1.028 | inconclusive |
| mixed-1000 replay, warm | 3, 3 | 6840.87 ms | - | 6734.98 ms | - | 1.020 | 0.961 to 1.041 | inconclusive |
| mixed-1000 replay event to prediction, median, cold | 66, 66 | 82.10 ms | 139.31 ms | 85.69 ms | 149.04 ms | 1.054 | 0.981 to 1.063 | inconclusive |
| mixed-1000 replay event to prediction, median, warm | 66, 66 | 45.55 ms | 158.65 ms | 45.90 ms | 152.33 ms | 1.019 | 0.986 to 1.052 | inconclusive |
| mixed-1000 replay event to prediction, p95, cold | 66, 66 | 82.10 ms | 139.31 ms | 85.69 ms | 149.04 ms | 1.014 | 0.963 to 1.158 | inconclusive |
| mixed-1000 replay event to prediction, p95, warm | 66, 66 | 45.55 ms | 158.65 ms | 45.90 ms | 152.33 ms | 1.118 | 0.940 to 1.172 | inconclusive |
| mixed-1000 replay CPU per announcement, cold | 3, 3 | 475.45 ms | - | 457.73 ms | - | 1.022 | 0.942 to 1.030 | inconclusive |
| mixed-1000 replay CPU per announcement, warm | 3, 3 | 453.18 ms | - | 438.64 ms | - | 1.019 | 0.945 to 1.053 | inconclusive |
| mixed-1000 peak memory of the process tree | 3, 3 | 121.0 MB | - | 120.7 MB | - | 0.997 | 0.988 to 1.004 | inconclusive |
| mixed-2000 conversion, cold | 3, 3 | 133.07 ms | - | 140.06 ms | - | 1.092 | 1.009 to 1.240 | inconclusive |
| mixed-2000 conversion, warm | 15, 15 | 128.24 ms | - | 143.00 ms | - | 1.069 | 1.028 to 1.213 | inconclusive |
| mixed-2000 transport, cold | 3, 3 | 42.08 ms | - | 42.61 ms | - | 0.997 | 0.924 to 1.082 | inconclusive |
| mixed-2000 transport, warm | 15, 15 | 42.11 ms | - | 45.54 ms | - | 1.070 | 1.008 to 1.105 | inconclusive |
| mixed-2000 replay, cold | 3, 3 | 32246.49 ms | - | 32592.16 ms | - | 1.043 | 1.002 to 1.054 | inconclusive |
| mixed-2000 replay, warm | 3, 3 | 31558.42 ms | - | 32396.73 ms | - | 1.027 | 1.001 to 1.108 | inconclusive |
| mixed-2000 replay event to prediction, median, cold | 66, 66 | 198.09 ms | 503.72 ms | 206.08 ms | 572.99 ms | 1.099 | 1.002 to 1.388 | inconclusive |
| mixed-2000 replay event to prediction, median, warm | 66, 66 | 203.06 ms | 547.53 ms | 199.01 ms | 571.70 ms | 0.980 | 0.878 to 1.489 | inconclusive |
| mixed-2000 replay event to prediction, p95, cold | 66, 66 | 198.09 ms | 503.72 ms | 206.08 ms | 572.99 ms | 1.083 | 1.049 to 1.256 | inconclusive |
| mixed-2000 replay event to prediction, p95, warm | 66, 66 | 203.06 ms | 547.53 ms | 199.01 ms | 571.70 ms | 1.010 | 0.953 to 1.178 | inconclusive |
| mixed-2000 replay CPU per announcement, cold | 3, 3 | 1635.91 ms | - | 1657.73 ms | - | 1.041 | 1.011 to 1.078 | inconclusive |
| mixed-2000 replay CPU per announcement, warm | 3, 3 | 1612.73 ms | - | 1654.09 ms | - | 1.026 | 1.001 to 1.113 | inconclusive |
| mixed-2000 peak memory of the process tree | 3, 3 | 163.5 MB | - | 164.8 MB | - | 1.001 | 0.997 to 1.008 | inconclusive |
| form-100 sweeps event to prediction, median, cold | 54, 54 | 17.83 ms | 36.72 ms | 17.70 ms | 42.72 ms | 1.017 | 0.955 to 1.058 | inconclusive |
| form-100 sweeps event to prediction, median, warm | 54, 54 | 17.76 ms | 40.10 ms | 18.40 ms | 41.88 ms | 1.042 | 1.015 to 1.055 | inconclusive |
| form-100 sweeps CPU per announcement | 3, 3 | 93.68 ms | - | 97.89 ms | - | 1.045 | 0.994 to 1.062 | inconclusive |
| form-100 sweeps peak memory of the process tree | 3, 3 | 229.5 MB | - | 230.2 MB | - | 1.004 | 0.992 to 1.102 | inconclusive |
| form-100 sweeps peak memory of Chromium | 3, 3 | 198.4 MB | - | 198.8 MB | - | 1.006 | 0.988 to 1.012 | not judged |
| form-100 sweeps Playwright wall time | 3, 3 | 11287.52 ms | - | 11539.84 ms | - | 1.022 | 1.004 to 1.044 | inconclusive |
| form-100 sweeps last test to finished reports | 3, 3 | 567.00 ms | - | 564.00 ms | - | 1.011 | 0.951 to 1.115 | inconclusive |
| form-100 sweeps last test to the last process gone | 3, 3 | 598.05 ms | - | 628.45 ms | - | 1.064 | 1.015 to 1.161 | inconclusive |
| form-100 sweeps browser transfer | 3, 3 | 1.7 MB | - | 1.7 MB | - | 0.995 | 0.863 to 1.009 | inconclusive |
| form-100 sweeps nodes sent to the runtime | 3, 3 | 374 | - | 374 | - | 1.000 | 1.000 to 1.000 | not judged |
| form-100 sweeps full reads fallen back to | 3, 3 | 5 | - | 4 | - | 0.800 | 0.800 to 1.000 | not judged |
| form-100 sweeps predictions with no event to time them from | 3, 3 | 2 | - | 2 | - | 1.000 | 1.000 to 1.000 | not judged |
| form-100 sweeps deepest queue | 3, 3 | 3 | - | 3 | - | 1.000 | 0.750 to 1.333 | not judged |
| form-100 sweeps arrival to handling | 368, 368 | 0.31 ms | 0.60 ms | 0.35 ms | 0.66 ms | 1.153 | 1.006 to 1.375 | not judged |
| form-100 sweeps part: capture | 3, 3 | 194.90 ms | - | 192.40 ms | - | 0.987 | 0.949 to 1.020 | not judged |
| form-100 sweeps part: conversion | 3, 3 | 103.70 ms | - | 97.00 ms | - | 0.995 | 0.932 to 1.033 | not judged |
| form-100 sweeps part: transport | 3, 3 | 5.30 ms | - | 4.84 ms | - | 1.003 | 0.915 to 1.006 | not judged |
| form-100 sweeps part: matching | 3, 3 | 0.25 ms | - | 0.26 ms | - | 1.038 | 1.006 to 1.075 | not judged |
| form-100 sweeps part: speech | 3, 3 | 533.00 ms | - | 508.00 ms | - | 1.002 | 0.910 to 1.011 | not judged |
| form-100 sweeps part: sweeps | 3, 3 | 615.00 ms | - | 659.00 ms | - | 1.032 | 0.913 to 1.125 | not judged |
| form-100 sweeps part: reporting | 3, 3 | 260.00 ms | - | 261.00 ms | - | 1.004 | 0.902 to 1.284 | not judged |
| form-100 sweeps Playwright overhead of the base (against the control) | 3, 3 | 10735.52 ms | - | 11287.52 ms | - | 1.051 | 1.046 to 1.056 | not judged |
| form-100 sweeps Playwright overhead of the candidate (against the control) | 3, 3 | 10735.52 ms | - | 11539.84 ms | - | 1.075 | 1.061 to 1.092 | not judged |
| form-100 nosweeps event to prediction, median, cold | 54, 54 | 17.74 ms | 36.76 ms | 18.24 ms | 37.94 ms | 1.018 | 1.015 to 1.019 | inconclusive |
| form-100 nosweeps event to prediction, median, warm | 54, 54 | 18.48 ms | 44.49 ms | 18.32 ms | 42.62 ms | 1.004 | 0.975 to 1.019 | inconclusive |
| form-100 nosweeps CPU per announcement | 3, 3 | 63.68 ms | - | 63.42 ms | - | 0.980 | 0.975 to 1.051 | inconclusive |
| form-100 nosweeps peak memory of the process tree | 3, 3 | 194.0 MB | - | 194.8 MB | - | 1.000 | 1.000 to 1.014 | inconclusive |
| form-100 nosweeps peak memory of Chromium | 3, 3 | 197.4 MB | - | 199.0 MB | - | 0.999 | 0.989 to 1.012 | not judged |
| form-100 nosweeps Playwright wall time | 3, 3 | 11237.84 ms | - | 11287.42 ms | - | 1.005 | 1.000 to 1.018 | inconclusive |
| form-100 nosweeps last test to finished reports | 3, 3 | 464.00 ms | - | 494.00 ms | - | 1.067 | 0.989 to 1.295 | inconclusive |
| form-100 nosweeps last test to the last process gone | 3, 3 | 515.87 ms | - | 530.98 ms | - | 1.033 | 1.029 to 1.303 | inconclusive |
| form-100 nosweeps browser transfer | 3, 3 | 1.7 MB | - | 1.7 MB | - | 1.000 | 0.987 to 1.006 | inconclusive |
| form-100 nosweeps nodes sent to the runtime | 3, 3 | 374 | - | 374 | - | 1.000 | 1.000 to 1.000 | not judged |
| form-100 nosweeps full reads fallen back to | 3, 3 | 4 | - | 4 | - | 1.000 | 1.000 to 1.000 | not judged |
| form-100 nosweeps predictions with no event to time them from | 3, 3 | 2 | - | 2 | - | 1.000 | 1.000 to 1.000 | not judged |
| form-100 nosweeps deepest queue | 3, 3 | 3 | - | 3 | - | 1.000 | 1.000 to 1.000 | not judged |
| form-100 nosweeps arrival to handling | 372, 372 | 0.30 ms | 0.70 ms | 0.31 ms | 0.62 ms | 1.086 | 0.831 to 1.192 | not judged |
| form-100 nosweeps part: capture | 3, 3 | 196.60 ms | - | 190.30 ms | - | 1.025 | 0.965 to 1.035 | not judged |
| form-100 nosweeps part: conversion | 3, 3 | 98.80 ms | - | 97.10 ms | - | 0.986 | 0.983 to 0.997 | not judged |
| form-100 nosweeps part: transport | 3, 3 | 5.04 ms | - | 5.04 ms | - | 1.020 | 0.927 to 1.037 | not judged |
| form-100 nosweeps part: matching | 3, 3 | 0.24 ms | - | 0.24 ms | - | 1.029 | 0.472 to 1.088 | not judged |
| form-100 nosweeps part: speech | 3, 3 | 530.00 ms | - | 527.00 ms | - | 0.994 | 0.975 to 1.017 | not judged |
| form-100 nosweeps part: sweeps | 3, 3 | 0.00 ms | - | 0.00 ms | - | 1.000 | 1.000 to 1.000 | not judged |
| form-100 nosweeps part: reporting | 3, 3 | 167.00 ms | - | 190.00 ms | - | 1.234 | 0.898 to 1.893 | not judged |
| form-100 nosweeps Playwright overhead of the base (against the control) | 3, 3 | 10735.52 ms | - | 11237.84 ms | - | 1.047 | 1.027 to 1.051 | not judged |
| form-100 nosweeps Playwright overhead of the candidate (against the control) | 3, 3 | 10735.52 ms | - | 11287.42 ms | - | 1.047 | 1.032 to 1.070 | not judged |
| mixed-1000 sweeps event to prediction, median, cold | 60, 60 | 161.24 ms | 406.26 ms | 170.67 ms | 411.37 ms | 0.993 | 0.880 to 1.726 | inconclusive |
| mixed-1000 sweeps event to prediction, p95, cold | 60, 60 | 161.24 ms | 406.26 ms | 170.67 ms | 411.37 ms | 1.129 | 0.760 to 1.244 | inconclusive |
| mixed-1000 sweeps event to prediction, median, warm | 60, 60 | 222.63 ms | 427.17 ms | 165.68 ms | 402.63 ms | 0.760 | 0.653 to 0.867 | inconclusive |
| mixed-1000 sweeps event to prediction, p95, warm | 60, 60 | 222.63 ms | 427.17 ms | 165.68 ms | 402.63 ms | 1.026 | 0.872 to 1.317 | inconclusive |
| mixed-1000 sweeps CPU per announcement | 3, 3 | 480.43 ms | - | 456.96 ms | - | 0.978 | 0.943 to 0.988 | inconclusive |
| mixed-1000 sweeps peak memory of the process tree | 3, 3 | 288.3 MB | - | 293.8 MB | - | 1.017 | 0.988 to 1.057 | inconclusive |
| mixed-1000 sweeps peak memory of Chromium | 3, 3 | 191.3 MB | - | 189.9 MB | - | 0.993 | 0.856 to 1.026 | not judged |
| mixed-1000 sweeps Playwright wall time | 3, 3 | 18661.17 ms | - | 18451.44 ms | - | 0.986 | 0.973 to 1.021 | inconclusive |
| mixed-1000 sweeps last test to finished reports | 3, 3 | 4891.00 ms | - | 4742.00 ms | - | 0.971 | 0.885 to 1.056 | inconclusive |
| mixed-1000 sweeps last test to the last process gone | 3, 3 | 4921.59 ms | - | 4783.39 ms | - | 0.972 | 0.886 to 1.065 | inconclusive |
| mixed-1000 sweeps browser transfer | 3, 3 | 12.5 MB | - | 12.5 MB | - | 1.017 | 0.918 to 1.083 | inconclusive |
| mixed-1000 sweeps nodes sent to the runtime | 3, 3 | 8014 | - | 8014 | - | 1.000 | 1.000 to 1.000 | not judged |
| mixed-1000 sweeps full reads fallen back to | 3, 3 | 23 | - | 23 | - | 1.043 | 0.913 to 1.095 | not judged |
| mixed-1000 sweeps predictions with no event to time them from | 3, 3 | 6 | - | 6 | - | 1.000 | 1.000 to 1.000 | not judged |
| mixed-1000 sweeps deepest queue | 3, 3 | 7 | - | 5 | - | 0.714 | 0.714 to 1.000 | not judged |
| mixed-1000 sweeps arrival to handling | 432, 432 | 16.63 ms | 176.78 ms | 3.97 ms | 129.03 ms | 0.217 | 0.032 to 0.404 | not judged |
| mixed-1000 sweeps part: capture | 3, 3 | 992.50 ms | - | 1011.00 ms | - | 1.020 | 0.930 to 1.054 | not judged |
| mixed-1000 sweeps part: conversion | 3, 3 | 1017.40 ms | - | 1033.20 ms | - | 1.016 | 0.995 to 1.029 | not judged |
| mixed-1000 sweeps part: transport | 3, 3 | 25.12 ms | - | 23.58 ms | - | 0.953 | 0.939 to 0.961 | not judged |
| mixed-1000 sweeps part: matching | 3, 3 | 1.48 ms | - | 1.82 ms | - | 1.240 | 1.116 to 1.512 | not judged |
| mixed-1000 sweeps part: speech | 3, 3 | 2600.00 ms | - | 2484.00 ms | - | 0.981 | 0.814 to 1.039 | not judged |
| mixed-1000 sweeps part: sweeps | 3, 3 | 11161.00 ms | - | 10927.00 ms | - | 0.999 | 0.944 to 1.003 | not judged |
| mixed-1000 sweeps part: reporting | 3, 3 | 278.00 ms | - | 275.00 ms | - | 1.034 | 0.965 to 1.050 | not judged |
| mixed-1000 sweeps Playwright overhead of the base (against the control) | 3, 3 | 13442.32 ms | - | 18661.17 ms | - | 1.388 | 1.265 to 1.410 | not judged |
| mixed-1000 sweeps Playwright overhead of the candidate (against the control) | 3, 3 | 13442.32 ms | - | 18451.44 ms | - | 1.373 | 1.248 to 1.418 | not judged |
| mixed-1000 nosweeps event to prediction, median, cold | 60, 60 | 166.01 ms | 380.65 ms | 204.86 ms | 421.25 ms | 1.270 | 0.898 to 1.512 | inconclusive |
| mixed-1000 nosweeps event to prediction, p95, cold | 60, 60 | 166.01 ms | 380.65 ms | 204.86 ms | 421.25 ms | 1.375 | 1.020 to 1.585 | inconclusive |
| mixed-1000 nosweeps event to prediction, median, warm | 60, 60 | 164.13 ms | 407.08 ms | 167.14 ms | 378.62 ms | 1.023 | 0.572 to 1.828 | inconclusive |
| mixed-1000 nosweeps event to prediction, p95, warm | 60, 60 | 164.13 ms | 407.08 ms | 167.14 ms | 378.62 ms | 1.077 | 0.532 to 1.401 | inconclusive |
| mixed-1000 nosweeps CPU per announcement | 3, 3 | 207.61 ms | - | 210.65 ms | - | 1.017 | 1.015 to 1.029 | inconclusive |
| mixed-1000 nosweeps peak memory of the process tree | 3, 3 | 250.6 MB | - | 242.7 MB | - | 0.989 | 0.968 to 0.990 | inconclusive |
| mixed-1000 nosweeps peak memory of Chromium | 3, 3 | 183.8 MB | - | 190.1 MB | - | 0.991 | 0.957 to 1.034 | not judged |
| mixed-1000 nosweeps Playwright wall time | 3, 3 | 14142.97 ms | - | 14194.34 ms | - | 1.004 | 1.000 to 1.007 | inconclusive |
| mixed-1000 nosweeps last test to finished reports | 3, 3 | 471.00 ms | - | 480.00 ms | - | 1.019 | 0.886 to 1.063 | inconclusive |
| mixed-1000 nosweeps last test to the last process gone | 3, 3 | 539.52 ms | - | 529.56 ms | - | 0.982 | 0.880 to 1.075 | inconclusive |
| mixed-1000 nosweeps browser transfer | 3, 3 | 11.6 MB | - | 11.0 MB | - | 0.918 | 0.884 to 1.182 | inconclusive |
| mixed-1000 nosweeps nodes sent to the runtime | 3, 3 | 8014 | - | 8014 | - | 1.000 | 1.000 to 1.000 | not judged |
| mixed-1000 nosweeps full reads fallen back to | 3, 3 | 21 | - | 20 | - | 0.909 | 0.905 to 1.200 | not judged |
| mixed-1000 nosweeps predictions with no event to time them from | 3, 3 | 6 | - | 6 | - | 1.000 | 1.000 to 1.000 | not judged |
| mixed-1000 nosweeps deepest queue | 3, 3 | 5 | - | 6 | - | 1.000 | 1.000 to 1.200 | not judged |
| mixed-1000 nosweeps arrival to handling | 432, 432 | 0.66 ms | 145.09 ms | 0.55 ms | 147.14 ms | 1.118 | 0.316 to 62.699 | not judged |
| mixed-1000 nosweeps part: capture | 3, 3 | 893.90 ms | - | 932.50 ms | - | 1.043 | 0.985 to 1.197 | not judged |
| mixed-1000 nosweeps part: conversion | 3, 3 | 992.80 ms | - | 986.70 ms | - | 1.019 | 0.950 to 1.035 | not judged |
| mixed-1000 nosweeps part: transport | 3, 3 | 24.58 ms | - | 24.08 ms | - | 0.978 | 0.900 to 0.980 | not judged |
| mixed-1000 nosweeps part: matching | 3, 3 | 2.01 ms | - | 1.63 ms | - | 0.751 | 0.736 to 0.859 | not judged |
| mixed-1000 nosweeps part: speech | 3, 3 | 2610.00 ms | - | 2635.00 ms | - | 1.018 | 0.982 to 1.019 | not judged |
| mixed-1000 nosweeps part: sweeps | 3, 3 | 0.00 ms | - | 0.00 ms | - | 1.000 | 1.000 to 1.000 | not judged |
| mixed-1000 nosweeps part: reporting | 3, 3 | 183.00 ms | - | 190.00 ms | - | 1.038 | 0.793 to 1.173 | not judged |
| mixed-1000 nosweeps Playwright overhead of the base (against the control) | 3, 3 | 13442.32 ms | - | 14142.97 ms | - | 1.052 | 0.958 to 1.060 | not judged |
| mixed-1000 nosweeps Playwright overhead of the candidate (against the control) | 3, 3 | 13442.32 ms | - | 14194.34 ms | - | 1.056 | 0.965 to 1.060 | not judged |
