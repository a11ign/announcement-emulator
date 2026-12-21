# Production exam 5: 38 fresh pages on worker 0.23.11 (A11-798)

**Verdict (Linux frozen): the 90% bar is met and the 2% class bar is not: Foresay reads 93.9% (build 160.0.8195.19) and 94.2% (build 159.0.8154.6) of units on 38 pages, and `unexplained, links` is 2.5% of units in both. The exam has 38 pages, not 40: the 8 reserves were used up (see the pages below).**
**The macOS readings were not measured** (below). The figure is reported as it is scored: no Foresay, scorer or worker change was made in this ticket, and no page was dropped after a reading started.

* **Fixed before any reading:** `rule.md` (pages, bars, scorer commit `1690c52355f8ee177dba56b0d0075289b2220477`, the lost-pages rule), `freeze.json`, `selection-frozen.json`; the capture on 2026-12-21 (jobs `fj-20261221T163448Z-2f909f` and the one recapture `fj-20261221T174520Z-395876`); the 38 in `held-out-pages.json`. Foresay is `30bff115f01161fe86dd511a2926ffdd4c2f821a` (`origin/main` when the first reading started; A11-797 is in it), `freeze-readings.json`. The scorer files match the rule's commit.
* **Compared with exam 4's 92.8%:** exam 5's saved pages are served with their timers stopped, exam 4's first capture was not (rule.md): the two figures are not the same measure, and exam 4's 22 pages are now part of the development set.

## Linux frozen readings (the verdict's basis)

| | build 160.0.8195.19 (Playwright 1.66.0) | build 159.0.8154.6 (1.65.2) |
|---|---|---|
| figure, on counts | **93.9%** (4471 of 4763 units) | **94.2%** (4489 of 4763 units) |
| 95% interval, 10,000 resamples of pages, seed 20261221 (`held-out/<build>/devtools-linux/page-counts.json`, `agreement/exam_interval.py`) | 92.5% to 95.3% | 92.9% to 95.6% |
| pages compared / pages in the exam | 35 / 38 (3 pages of `other page state`, not compared) | 35 / 38 |
| bar: at least 90.0% on 20 or more pages | met | met |
| bar: no class above 2.0% of units | **not met**: `unexplained, links` 118 units = 2.5% | **not met**: the same 118 units |
| second reading of the fleet (the spread) | 93.8% (4444 of 4736), 0.0 points apart | 94.2% (4462 of 4736) |
| with the 51 units the fleet's two captures disagree on counted too | 93.6% (4507 of 4814) | 94.0% (4525 of 4814) |
| with the 18 units of sweeps the fleet did not finish counted too | 93.9% (4489 of 4781) | 94.3% (4507 of 4781) |
| both of those counted together (computed here from the two lines above) | 93.6% (4525 of 4832) | 94.0% (4543 of 4832) |
| the 3 pages the measure could not compare, their fleet units counted as missed | 85.0% (4471 of 5258) | 85.4% (4489 of 5258) |
| the fleet's agreement with itself (units both captures were told the same) | 98.9% (4763 of 4814) | the same |

* **Classes over 1% of units:** only `unexplained, links` (118 units, 2.5%). It is judged unit by unit in `unexplained-stops.md` and `unexplained-links-units.json`: all 118 are Foresay's own by the units table, none is fleet page state or walk start; 108 of them are the tail of a links list the fleet's sweep stopped on `budget` (the worker's walk and the measure do not know that stop), 10 have open causes. The Owner has filed the worker and the measure tickets for this; **exam 5 requests neither**, and its figure and verdict stay as scored.
* **The two builds' misses are nearly the same:** 631 and 524 rows; the 107 rows only build 160 has are P03 (one page, 77 units) and 30 others (`patterns.md`).
* **Lost pages, by `rule.md`:** the lost pages have no fleet units, so their count as missed is not computed; 10 of the 48 frozen pages are not in the exam as first listed: 8 pages whose second pass recorded the window title `Taskbar` (each a box's first capture of the job: a box fault, not the page's) were replaced by the 8 reserves in listed order, and 2 more places are empty: page 18661 (the browser's own error page on the first pass) and page 18605 (both passes failed with an empty structure, once again on the one recapture). No reserve was left. The figure with the three pages the measure could not compare counted as missed is in the table.

## Pages in and out

600 candidates, 424 answered the same twice, 120 passed the DOM test and final-address rule, 88 the frozen gate, 85 the page check, 48 chosen and frozen (40 exam, 8 reserves) (`selection.md`); capture: 96 captures in the first job, 93 done; 8 pages swapped for reserves, 2 places lost, **38 pages in the exam** (`substitutions.json`, `boxes.md`); readings: 35 compared, 3 `other page state` (18663, 18628 and 18660: the banner was dismissed for the fleet and open for Foresay's browser, as the reading says).

## macOS (live pages, CI): not measured, for either build

**Both macOS builds are reported as not measured: the last allowed run (50875936049) lost shards to no runner (3 of its 8 cancelled: build 160 shards 1 and 3, build 159 shard 2), as `rule.md` says.** There is no further macOS run for this exam. The class judgment below the figures is therefore of the Linux readings only, the ones that were scored.

`rule.md` allows a job that gets no macOS runner two re-runs, and then the build is reported as not measured. Three runs of the workflow (`macos-run.txt`: 50866366161, then 50870367208 and 50875936049, each after a re-stamp) each lost shards that waited 15 to 30 minutes for a macOS runner and were cancelled. In run 1 build 160 had shards 1 to 3 and build 159 shards 2 and 3; in run 3 build 160 had shards 2 and 4 and build 159 shards 1, 3 and 4. **No run had all four shards of either build.** Shards of different runs were not put together, since the live pages are read at different times. **There is no macOS figure for exam 5, and none is estimated.** This is not a result about Foresay: it is a CI capacity result.

## The misses

Every raw miss of the Linux readings (there are no macOS ones) is in one of 14 patterns, each with its count, pages, an example and three whys (`patterns.md`, `patterns.json`, `agreement/check_patterns.py`). The largest, P01, is the `budget`-cut lists (336 / 328 units). P01 and P03 have tickets (A11-804, A11-805, A11-807); requests for P06, P04 and P05 are handed to the ticket writer, and those for the other nine are ready in `patterns.json`, not yet sent (`patterns.md`, "Tickets").
