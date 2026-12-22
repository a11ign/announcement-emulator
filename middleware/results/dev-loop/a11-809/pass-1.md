# A11-809 pass 1: the baseline, with exam 5's pages in the development set

2026-12-22, pass `a809-1e`: `SHARDS=6 sh agreement/dev_loop.sh <out> --pass a809-1e --primary-only --record`, the branch's first commit on `main` at f9684c4, one reading job per build, 129 development pages read, 119 of them compared (60 of the loop's own, 24 of exam 4, 35 of exam 5's 38). 33 min 20 s. The recordings are kept on the host.

The figures are development figures on seen pages.

| | Chromium 160 | Chromium 159 |
|---|---|---|
| figure | **98.2%** (14581 / 14846) | **98.2%** (14585 / 14846) |
| share of the fleet's units in the figure | **55.1%** (14846 / 26927) | **55.1%** (14846 / 26927) |

| set | pages | Chromium 160 | Chromium 159 | share |
|---|---|---|---|---|
| development | 60 | 98.3% (7537 / 7671) | 98.3% (7538 / 7671) | 55.4% (7671 / 13854) |
| exam 4 | 24 | 98.6% (2379 / 2412) | 98.7% (2380 / 2412) | 47.2% (2412 / 5107) |
| exam 5 | 35 | 97.9% (4665 / 4763) | 98.0% (4667 / 4763) | 59.8% (4763 / 7966) |

No class is over 1.5%.

## What this pass checked

* **Replay equals the reading.** `replay_pass.sh` over these recordings, then `replay_pass.py equal`: "the figure and every unit of the two passes are the same". The replay used the step plans the reading kept (`sweep-plans.json`, in the readings folder).
* **Exam 5's misses, grouped again:** [`patterns.md`](patterns.md).

## Readings that produced nothing

Four earlier attempts at this baseline ended with no figure: stopped by the Owner or by this run, because the host was out of memory (the reader's leak, A11-812). They are not counted as passes. One start before them ended at once, on a snapshot port another reading held, and read nothing.

## Not comparable with a later reading as it stands

A11-816 and A11-822 merged after this reading. A11-816 changes how a sweep ends (`runtime/sweeper.py`), so a difference between this pass and a later one can be theirs rather than a fix's. A fix must not be judged against this pass without accounting for that.

## Open from this reading

Against A11-805's scoring of exam 5 (an older commit, another reading), some units differ both ways. Two were looked at, because they are in the figure:

* **18662, stops:** Foresay says `list item, focused, …` where NVDA says the item's name first: stops 4 and 6 on both builds, stop 7 on 159 only. A11-805's scoring did not miss stops 4 and 6.
* **18631, the links `Freshman` to `International` (159 only):** the walk has no such stop.

The 159 recordings of both pages, replayed with A11-812's two `emu/` files reverted, give the same stops, so A11-812 is not the cause. Neither has a cause yet. A replay cannot test the capture side, so step 2's recorded reading shows whether they hold.
