# A11-1150: a reading of 24 pages before and after (30 December 2026)

`dev_loop.sh --only` of 18 pages, the 8 slowest of owner-17 among them, with the 6 guard pages it adds; one build (Chromium 160.0.8195.19), `SHARDS=8`, `--record`. Base: `3c174aac`. Branch: `5b5208f7`. Counts and ports only.

## The first reading of each side

| | base (dealt) | branch (queue) |
|---|---|---|
| copies | 8 | 6 (a lease of 8 cores; 8 were asked) |
| wall time, build and scoring included | 28 min 56 s | 27 min 20 s |
| first page's start to last page's end | 27.3 min | 25.7 min |
| idle copy-minutes, copies x span less the tests' own time | 88.4 | 17.9 |
| idle copy-minutes as the reading prints them (a run's start counts as busy) | not printed | 5.3 |
| expected, said at the start | 5 min (from the last `--only` time a page) | 25.5 min |
| largest copy's memory (limit 2304 MiB), kills | 2021 MiB, 0 | 1989 MiB, 0 |

The branch had two copies fewer. Its reading is bounded by its slowest page, 18112, at 23.8 min.

## Units

18 of the 24 pages had the same count of agreed units on both sides in the first reading. The six that did not were read once more on each side (branch: 3 copies; base: 1 worker). Agreed units in the figure, of the page's units:

| page | units | base 1 | base 2 | branch 1 | branch 2 |
|---|---|---|---|---|---|
| 18112 | 347 | 346 | 346 | 344 | 346 |
| 18173 | 356 | 356 | 356 | 206 | 356 |
| 18160 | 292 | 291 | 291 | 290 | 291 |
| 18100 | 171 | 171 | 170 | 170 | 171 |
| 18151 | 149 | 149 | 149 | 148 | 149 |
| 18139 | 202 | 200 | 201 | 201 | 200 |

Every second reading of the branch gives a count the base gave. 18173's first branch reading lost its Tab walk (no Tab moved the focus) and is filed as a finding of its own. These are counts for each page, not a comparison unit by unit.

## The three slowest pages (branch, first reading)

| page | whole | before the lists | the load's lists | the second reading of the lists | Tab walk and the rest |
|---|---|---|---|---|---|
| 18112 | 1430 s | 6 s | 104 s | 1327 s | 68 s |
| 18519 | 1294 s | 8 s | 57 s | 1170 s | 103 s |
| 18144 | 1051 s | 3 s | 167 s | 679 s | 325 s |

The two list readings overlap, so a row's parts can add up to more than the whole.
