# A11-613: the heavy matrix, before and after the reader process

A11-598's heavy matrix (`foresay test --project=heavy --workers 1` of the sample suite, both specs: `heavy.spec.ts` and `after-a-large-page.spec.ts`), at `HELD_MS=500` and `HELD_MS=1000`, on the base (`64a79f4`, A11-598 merged) and on the branch of A11-613.

**The matrix was stopped early by owner decision** (ticket A11-613, Decisions, 2026-12-15): the branch lost no events in 8 of 8 runs against base losing events in 7 of 8, and four more runs could not change that. What follows is every run that finished, as it is: n is 5 (base, 500), 4 (base, 1000), 4 (branch, 500), 4 (branch, 1000). A run of the branch at 500 that was under way when the matrix was stopped is not counted.

Method: one host (the agents host, 4 cores a worker shares with the runs), one worker, runs alternating base and branch, a lean bundle of each side (`bundle/build.sh linux-x64`), Playwright 1.65.2 with Chromium 159.0.8154.6, sweeps on, the sample project copied to a scratch directory on its own port. Worker memory is the proportional set size of the runtime's Python processes (`main.py`, `sweeper.py`, and on the branch `page_reader.py`), sampled during the run; the peak is of the sum. "Last heavy test" is the last test of `heavy.spec.ts` (`the rows are walked and a note is typed, 4`), and "last short test" the last of `after-a-large-page.spec.ts` (`a short note is typed on a small page, 3`); a test lost events where its report lists any under `lostEvents`.

## Result

| | base, 500 | branch, 500 | base, 1000 | branch, 1000 |
|---|---|---|---|---|
| runs | 5 | 4 | 4 | 4 |
| last heavy test lost events | 4 of 5 | 0 of 4 | 4 of 4 | 0 of 4 |
| last short test lost events | 2 of 5 | 0 of 4 | 0 of 4 | 0 of 4 |
| events lost in the run, each run | 0, 17, 6, 19, 10 | 0, 0, 0, 0 | 6, 6, 68, 6 | 0, 0, 0, 0 |
| time of the tests, s: median (range) | 56.8 (55.4–62.4) | 45.3 (43.7–45.4) | 56.6 (56.5–56.7) | 46.2 (45.7–47.5) |
| wait at the end, s | 1154 (1031–1340) | 1351 (1329–1526) | 1036 (790–1043) | 1334 (1323–1552) |
| whole run, s | 1217 (1092–1408) | 1416 (1380–1580) | 1098 (853–1108) | 1387 (1377–1608) |
| worker peak memory, MB (all processes) | 10064 (9345–11177) | 12022 (9599–12309) | 9981 (7821–10007) | 12312 (9277–12353) |
|   of it, `main.py`, MB | 8762 (8705–10798) | 10734 (9009–10879) | 8660 (6872–8671) | 10735 (8704–10774) |
|   of it, reader processes, MB (at most 4 at once) | – | 816, 792, 741, 820 | – | 821, 463, 791, 698 |
| bootMs | 336 (228–629) | 296 (249–386) | 254 (227–294) | 358 (229–1105) |
| trees read (snapshots), each run | 10, 6, 7, 6, 8 | 23, 24, 24, 23 | 10, 10, 10, 10 | 23, 23, 22, 22 |
| treeReads failed, each run | 0, 5, 4, 5, 2 | 0, 1, 1, 0 | 3, 3, 3, 3 | 1, 1, 0, 1 |
| treeReads inProcess, each run | – | 0, 0, 0, 0 | – | 0, 0, 0, 0 |
| sweeps made, each run | 8, 6, 7, 6, 7 | 8, 8, 8, 8 | 7, 7, 6, 7 | 8, 8, 8, 8 |
| speech time in the runtime, s | 598 (485–641) | 636 (624–702) | 486 (376–498) | 629 (623–816) |

Host load (1-minute average) before each run was 1.4 to 13.0 (13.0 before base 500 run 4, 12.1 before base 1000 run 3, 10.1 before base 500 run 5; under 7 before every branch run). Base 1000 run 3 has the shortest wait (790 s) and the most events lost (68); the other base runs do not follow the load.

## What it says

- **The loss is gone.** The branch lost no events in any of its 8 runs, in any test. The base lost events in the last heavy test in 8 of its 9 runs, and in the last short test in 2 of its 5 at 500. Another measure, `treeReads.failed` (a tree that could not be read: the page had gone or was navigating), is 2 to 5 in 8 of the base's 9 runs and 0 or 1 in the branch's; what the branch's one read was the run does not record, and it cost no event.
- **The tests are 10 to 11 s faster** (about 56 s on the base, about 45 s on the branch), because the large page no longer holds the runtime's lock while a test waits for its first read.
- **The wait at the end and the whole run are longer, by about 300 s**, and that is not a cost moved off the path of a test: it is the runtime doing work the base did not do. The base lost the trees of the page after the large one (10 snapshots a run against 22 to 24 on the branch, 6 or 7 sweeps against 8, each sweep about 135 s), so it had less to sweep and say. The wait at the end is the sweeps and the speech after the last test (the heavy page has 48,000 nodes), which `predict.py` and `sweeper.py` do, and which this ticket does not change. Making it shorter is another ticket.
- **Memory is higher:** the worker's peak is 12.3 GB at the branch's highest and 12.0 GB at its median, against 10.0 GB at the base's median; the reader processes are 0.5 to 0.8 GB of it at their peak, and `main.py` 10.7 GB against 8.7 GB (not explained here; the branch has the trees of the pages the base lost). Two branch runs peaked at 9.3 and 9.6 GB, below the base's median. `bootMs` is the same on both sides but for one branch run at 1,105 ms.
- **No read was made in the runtime's process on the branch** (`treeReads.inProcess` is 0 in every run): every page of the heavy suite was read by a reader process.

## Every run

| run | tests s | wait at end s | whole run s | events lost | last heavy | last short | peak MB | trees | failed | inProcess |
|---|---|---|---|---|---|---|---|---|---|---|
| base-held1000-1 | 56.6 | 1043.3 | 1108.0 | 6 | 1 | 0 | 9990 | 10 | 3 | – |
| base-held1000-2 | 56.5 | 1034.9 | 1096.6 | 6 | 1 | 0 | 9972 | 10 | 3 | – |
| base-held1000-3 | 56.7 | 789.8 | 852.7 | 68 | 1 | 0 | 7821 | 10 | 3 | – |
| base-held1000-4 | 56.6 | 1036.5 | 1098.8 | 6 | 1 | 0 | 10007 | 10 | 3 | – |
| base-held500-1 | 61.4 | 1340.5 | 1408.2 | 0 | 0 | 0 | 11177 | 10 | 0 | – |
| base-held500-2 | 55.5 | 1031.0 | 1092.0 | 17 | 1 | 1 | 10089 | 6 | 5 | – |
| base-held500-3 | 55.4 | 1031.5 | 1092.9 | 6 | 1 | 0 | 10064 | 7 | 4 | – |
| base-held500-4 | 56.8 | 1154.4 | 1217.1 | 19 | 1 | 1 | 10018 | 6 | 5 | – |
| base-held500-5 | 62.4 | 1170.6 | 1240.4 | 10 | 1 | 0 | 9345 | 8 | 2 | – |
| branch-held1000-1 | 46.1 | 1330.1 | 1382.5 | 0 | 0 | 0 | 12353 | 23 | 1 | 0 |
| branch-held1000-2 | 46.3 | 1322.6 | 1377.0 | 0 | 0 | 0 | 12348 | 23 | 1 | 0 |
| branch-held1000-3 | 47.5 | 1551.9 | 1607.7 | 0 | 0 | 0 | 9277 | 22 | 0 | 0 |
| branch-held1000-4 | 45.7 | 1338.8 | 1391.0 | 0 | 0 | 0 | 12277 | 22 | 1 | 0 |
| branch-held500-1 | 45.4 | 1330.2 | 1381.7 | 0 | 0 | 0 | 12309 | 23 | 0 | 0 |
| branch-held500-2 | 43.7 | 1329.4 | 1379.5 | 0 | 0 | 0 | 12278 | 24 | 1 | 0 |
| branch-held500-3 | 45.4 | 1371.4 | 1449.5 | 0 | 0 | 0 | 11766 | 24 | 1 | 0 |
| branch-held500-4 | 45.3 | 1526.2 | 1579.9 | 0 | 0 | 0 | 9599 | 23 | 0 | 0 |

"last heavy" and "last short" are the number of lost-event entries of the test's report (0: none).

The per-run `run.json` and report of each run are not committed (each is megabytes of speech); the tables above are made from them.

## The test that does not need a browser

`middleware/runtime/test_fast_close.py` `AFastTestAfterALargePage.test_it_has_a_tree_though_the_runtime_holds_pythons_lock_with_the_large_page`: a fake browser in its own process, a small page that closes 1.0 s after its tree was first asked for, and a hold of Python's lock in the runtime's process for 3.0 s, which is what converting a large tree does. On the base the page that closed has no tree (`failed` is 1) in 3 of 3 runs; on the branch it has one, read by its own process, in every run. (Those runs are of the test as it was then: since A11-1182 the small page closes when the hold ends, not 1.0 s after.)
