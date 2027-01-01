# Foresay benchmark: inconclusive

Base `cc5541866acfe29ce6d8eb47145ce8118d84efcf` (753bd9517402), candidate `124160c3686aec3578e1e195ed96e1d647cfca09` (9f2c7cc22191).
AMD Ryzen 7 6800H with Radeon Vega Mobile Gfx, 16 cores, 30 GB, load at start [7.35, 5.93, 5.11]. Python 3.14.4, inputs recorded in Chromium 161.0.8219.4.
Same predictions as the base: **no**. Agreement with NVDA: not measured.

## Differences in what was predicted

    mixed-1000: records missing {'speech': 1}
    mixed-1000: records added {'speech': 1}
      -{"cause": "load", "kind": "speech", "node": {"name": "Made mixed page", "role": "rootWebArea", "uid": 0}, "page": 0, "shape": ["NAME", "ROLE"], "t": 1798760941079, "text": "Made mixed page, document 
      +{"cause": "load", "kind": "speech", "node": {"name": "Made mixed page", "role": "rootWebArea", "uid": 0}, "page": 0, "shape": ["NAME", "ROLE"], "t": 1798760941079, "text": "Made mixed page, document 
    mixed-2000: records missing {'speech': 1}
    mixed-2000: records added {'speech': 1}
      -{"cause": "load", "kind": "speech", "node": {"name": "Made mixed page", "role": "rootWebArea", "uid": 0}, "page": 0, "shape": ["NAME", "ROLE"], "t": 1798760961216, "text": "Made mixed page, document 
      +{"cause": "load", "kind": "speech", "node": {"name": "Made mixed page", "role": "rootWebArea", "uid": 0}, "page": 0, "shape": ["NAME", "ROLE"], "t": 1798760961216, "text": "Made mixed page, document 
    mixed-1000 (with sweeps): records missing {'speech': 1}
    mixed-1000 (with sweeps): records added {'speech': 1}
      -{"cause": "load", "kind": "speech", "node": {"name": "Made mixed page", "role": "rootWebArea", "uid": 0}, "page": 0, "shape": ["NAME", "ROLE"], "t": 1798760941079, "text": "Made mixed page, document 
      +{"cause": "load", "kind": "speech", "node": {"name": "Made mixed page", "role": "rootWebArea", "uid": 0}, "page": 0, "shape": ["NAME", "ROLE"], "t": 1798760941079, "text": "Made mixed page, document 
    mixed-2000 (with sweeps): records missing {'speech': 1}
    mixed-2000 (with sweeps): records added {'speech': 1}
      -{"cause": "load", "kind": "speech", "node": {"name": "Made mixed page", "role": "rootWebArea", "uid": 0}, "page": 0, "shape": ["NAME", "ROLE"], "t": 1798760961216, "text": "Made mixed page, document 
      +{"cause": "load", "kind": "speech", "node": {"name": "Made mixed page", "role": "rootWebArea", "uid": 0}, "page": 0, "shape": ["NAME", "ROLE"], "t": 1798760961216, "text": "Made mixed page, document 

## Could not be decided

None.

## Accessibility nodes, as counted

- form-100: 103
- mixed-1000: 1037
- mixed-2000: 2373

## Pairs run

- form-100: 3
- mixed-1000: 3
- mixed-2000: 3

## Counts

| limit | case | stage | counted | from | to | ratio | at most | |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| base | form-100 | conversion | calls | 47453 | 32977 | 0.695 | 1.25 |  |
| base | form-100 | conversion | nodes | 103 | 103 | 1.0 | 1.25 |  |
| base | form-100 | transport | calls | 161 | 161 | 1.0 | 1.25 |  |
| base | form-100 | transport | nodes | 103 | 103 | 1.0 | 1.25 |  |
| base | form-100 | transport | bytes | 60831 | 60831 | 1.0 | 1.25 |  |
| base | form-100 | replay | calls | 2066313 | 2066607 | 1.0 | 1.25 |  |
| base | mixed-1000 | conversion | calls | 697606 | 340540 | 0.488 | 1.25 |  |
| base | mixed-1000 | conversion | nodes | 1037 | 1037 | 1.0 | 1.25 |  |
| base | mixed-1000 | transport | calls | 1118 | 1118 | 1.0 | 1.25 |  |
| base | mixed-1000 | transport | nodes | 1037 | 1037 | 1.0 | 1.25 |  |
| base | mixed-1000 | transport | bytes | 670608 | 670608 | 1.0 | 1.25 |  |
| base | mixed-1000 | replay | calls | 18798574 | 18798934 | 1.0 | 1.25 |  |
| base | mixed-2000 | conversion | calls | 1618654 | 776453 | 0.48 | 1.25 |  |
| base | mixed-2000 | conversion | nodes | 2373 | 2373 | 1.0 | 1.25 |  |
| base | mixed-2000 | transport | calls | 2477 | 2477 | 1.0 | 1.25 |  |
| base | mixed-2000 | transport | nodes | 2373 | 2373 | 1.0 | 1.25 |  |
| base | mixed-2000 | transport | bytes | 1549338 | 1549338 | 1.0 | 1.25 |  |
| base | mixed-2000 | replay | calls | 29673160 | 29673520 | 1.0 | 1.25 |  |
| growth | mixed-2000 | conversion | calls | 340540 | 776453 | 2.28 | 2.5 |  |
| growth | mixed-2000 | conversion | nodes | 1037 | 2373 | 2.288 | 2.5 |  |
| growth | mixed-2000 | transport | calls | 1118 | 2477 | 2.216 | 2.5 |  |
| growth | mixed-2000 | transport | nodes | 1037 | 2373 | 2.288 | 2.5 |  |
| growth | mixed-2000 | transport | bytes | 670608 | 1549338 | 2.31 | 2.5 |  |
| growth | mixed-2000 | replay | calls | 18798934 | 29673520 | 1.578 | 2.5 |  |

Calls do not show the cost of one large C call (a `json.dumps`, a comparison of dictionaries): the nodes and bytes handled are counted beside them.

## The targets, which are not limits

- 50% lower p95 latency on large pages: not affected (0 of 2 figures met it; ratios 0.994 to 0.999)
- 30% lower peak memory of the process tree: not affected (0 of 3 figures met it; ratios 0.998 to 1.009)
- 50% lower end-of-suite drain: not measured

## Times and memory

Noise floor, from the base against itself: 0.357. Memory: Pss of /proc/<pid>/smaps_rollup, every 50 ms, so a shorter spike is missed. A p95 is given from 20 samples. Cold is the first pass of a new process, warm a later one. A browser figure of Playwright overhead has the control as its base column. Browser figures named `sweeps` or `nosweeps` are Foresay with and without its sweeps. Processor time is that of the runtimes, page readers and sweepers; memory is Playwright's main process and those.

| figure | samples (base, candidate) | base median | base p95 | candidate median | candidate p95 | ratio | 95% interval | verdict |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| form-100 conversion, cold | 3, 3 | 8.37 ms | - | 5.87 ms | - | 0.710 | 0.663 to 0.775 | inconclusive |
| form-100 conversion, warm | 15, 15 | 6.40 ms | - | 4.88 ms | - | 0.767 | 0.740 to 0.768 | inconclusive |
| form-100 transport, cold | 3, 3 | 3.45 ms | - | 2.02 ms | - | 0.604 | 0.434 to 0.911 | not judged |
| form-100 transport, warm | 15, 15 | 1.34 ms | - | 1.33 ms | - | 0.994 | 0.985 to 1.024 | not judged |
| form-100 replay, cold | 3, 3 | 1228.62 ms | - | 1278.56 ms | - | 1.039 | 1.001 to 1.137 | inconclusive |
| form-100 replay, warm | 3, 3 | 1187.70 ms | - | 1155.58 ms | - | 0.973 | 0.933 to 1.071 | inconclusive |
| form-100 replay event to prediction, median, cold | 57, 57 | 8.58 ms | 23.29 ms | 8.50 ms | 23.12 ms | 0.983 | 0.974 to 1.031 | inconclusive |
| form-100 replay event to prediction, median, warm | 57, 57 | 8.58 ms | 10.17 ms | 8.47 ms | 10.97 ms | 0.993 | 0.969 to 1.028 | inconclusive |
| form-100 replay CPU per announcement, cold | 3, 3 | 85.79 ms | - | 87.89 ms | - | 1.025 | 1.000 to 1.115 | inconclusive |
| form-100 replay CPU per announcement, warm | 3, 3 | 65.79 ms | - | 63.68 ms | - | 0.968 | 0.959 to 1.060 | inconclusive |
| form-100 peak memory of the process tree | 3, 3 | 87.7 MB | - | 88.4 MB | - | 1.001 | 0.997 to 1.010 | inconclusive |
| mixed-1000 conversion, cold | 3, 3 | 91.08 ms | - | 58.04 ms | - | 0.637 | 0.578 to 0.671 | inconclusive |
| mixed-1000 conversion, warm | 15, 15 | 91.64 ms | - | 55.30 ms | - | 0.584 | 0.559 to 0.773 | inconclusive |
| mixed-1000 transport, cold | 3, 3 | 18.45 ms | - | 19.53 ms | - | 1.011 | 0.961 to 1.282 | inconclusive |
| mixed-1000 transport, warm | 15, 15 | 18.96 ms | - | 18.35 ms | - | 0.951 | 0.916 to 1.386 | inconclusive |
| mixed-1000 replay, cold | 3, 3 | 7178.97 ms | - | 7373.96 ms | - | 1.027 | 1.022 to 1.053 | inconclusive |
| mixed-1000 replay, warm | 3, 3 | 6987.10 ms | - | 7045.58 ms | - | 1.006 | 0.994 to 1.087 | inconclusive |
| mixed-1000 replay event to prediction, median, cold | 66, 66 | 85.29 ms | 143.76 ms | 89.06 ms | 143.47 ms | 0.959 | 0.707 to 1.438 | inconclusive |
| mixed-1000 replay event to prediction, median, warm | 66, 66 | 43.79 ms | 163.32 ms | 46.96 ms | 147.24 ms | 1.060 | 1.015 to 1.176 | inconclusive |
| mixed-1000 replay event to prediction, p95, cold | 66, 66 | 85.29 ms | 143.76 ms | 89.06 ms | 143.47 ms | 0.999 | 0.972 to 1.079 | inconclusive |
| mixed-1000 replay event to prediction, p95, warm | 66, 66 | 43.79 ms | 163.32 ms | 46.96 ms | 147.24 ms | 0.964 | 0.906 to 1.026 | inconclusive |
| mixed-1000 replay CPU per announcement, cold | 3, 3 | 457.73 ms | - | 467.73 ms | - | 1.028 | 1.022 to 1.062 | inconclusive |
| mixed-1000 replay CPU per announcement, warm | 3, 3 | 454.55 ms | - | 469.09 ms | - | 1.024 | 1.009 to 1.080 | inconclusive |
| mixed-1000 peak memory of the process tree | 3, 3 | 119.4 MB | - | 119.7 MB | - | 1.009 | 1.002 to 1.015 | inconclusive |
| mixed-2000 conversion, cold | 3, 3 | 218.26 ms | - | 140.70 ms | - | 0.641 | 0.606 to 0.682 | inconclusive |
| mixed-2000 conversion, warm | 15, 15 | 216.41 ms | - | 138.99 ms | - | 0.665 | 0.584 to 0.678 | inconclusive |
| mixed-2000 transport, cold | 3, 3 | 40.41 ms | - | 42.04 ms | - | 1.044 | 0.830 to 1.532 | inconclusive |
| mixed-2000 transport, warm | 15, 15 | 43.21 ms | - | 44.20 ms | - | 1.061 | 0.976 to 1.279 | inconclusive |
| mixed-2000 replay, cold | 3, 3 | 32931.52 ms | - | 33268.44 ms | - | 1.038 | 0.975 to 1.051 | inconclusive |
| mixed-2000 replay, warm | 3, 3 | 33161.80 ms | - | 32607.85 ms | - | 0.983 | 0.940 to 1.005 | inconclusive |
| mixed-2000 replay event to prediction, median, cold | 66, 66 | 209.58 ms | 553.96 ms | 223.41 ms | 612.21 ms | 1.076 | 0.978 to 1.089 | inconclusive |
| mixed-2000 replay event to prediction, median, warm | 66, 66 | 215.12 ms | 606.55 ms | 207.01 ms | 622.42 ms | 0.943 | 0.901 to 0.977 | inconclusive |
| mixed-2000 replay event to prediction, p95, cold | 66, 66 | 209.58 ms | 553.96 ms | 223.41 ms | 612.21 ms | 0.999 | 0.993 to 1.235 | inconclusive |
| mixed-2000 replay event to prediction, p95, warm | 66, 66 | 215.12 ms | 606.55 ms | 207.01 ms | 622.42 ms | 0.994 | 0.742 to 1.125 | inconclusive |
| mixed-2000 replay CPU per announcement, cold | 3, 3 | 1681.82 ms | - | 1719.09 ms | - | 1.047 | 0.979 to 1.054 | inconclusive |
| mixed-2000 replay CPU per announcement, warm | 3, 3 | 1698.64 ms | - | 1672.73 ms | - | 0.985 | 0.936 to 1.009 | inconclusive |
| mixed-2000 peak memory of the process tree | 3, 3 | 164.6 MB | - | 164.5 MB | - | 0.998 | 0.993 to 1.011 | inconclusive |
