# Production exam 6: 40 fresh pages on worker 0.23.11 (A11-824)

**Verdict (Linux frozen): the 90% bar and the 2% class bar are both met, but the figure covers less than half of what the fleet said: Foresay reads 97.1% (build 160.0.8195.19) and 97.2% (build 159.0.8154.6) of the units compared, on 37 pages, and those are 3402 of the fleet's 8009 units (coverage 42.5%) on the exam's 40 pages.**
**On macOS, reading the live pages, Foresay reads 94.3% (build 160.0.8195.19) and 94.0% (build 159.0.8154.6) of the units compared, on 35 and 36 pages, and those are 3115 and 3201 of the fleet's 8009 units (coverage 38.9% and 40.0%)** (A11-828, below; a second reading gave 94.0% and 93.6%; it does not change the Linux verdict). The figure is reported as it is scored: no Foresay, scorer or worker change was made, and no page was dropped after a reading started.

* **Fixed before any reading** (pushed in this order): `rule.md`, the 56 pages and `freeze.json`; the capture on 2026-12-22 (jobs `fj-20261222T011541Z-2065db` and the one recapture `fj-20261222T024626Z-3da2cd`), the 40 in `held-out-pages.json` and their step plans; `freeze-readings.json`. Foresay and the scorer are both `origin/main` at `480ee91`. One 160 reading was started a minute before that file was pushed, was stopped, kept nothing and was never scored.
* **Compared with exam 5:** its reading with step plans gave 97.8% / 98.3% (**not its published 93.9% / 94.2%**, which was made without them), with 59.8% coverage. Exam 6 reads 0.7 to 1.1 points lower and covers 17 points less. Different pages, so neither difference says Foresay changed.

## Linux frozen readings

| | build 160.0.8195.19 (Playwright 1.66.0) | build 159.0.8154.6 (1.65.2) |
|---|---|---|
| figure, on counts | **97.1%** (3305 of 3402) | **97.2%** (3308 of 3402) |
| 95% interval, 10,000 resamples of pages, seed 20261222 | 94.9% to 98.8% | 95.0% to 98.9% |
| pages compared / in the exam | 37 / 40 (3 `other page state`) | 37 / 40 |
| **coverage**: units in the figure of all the fleet's units | **42.5%** (3402 of 8009) | **42.5%** (3402 of 8009) |
| with every unit left out counted as missed (the 3 uncompared pages' units included) | 41.3% | 41.3% |
| largest class (bar: none above 2.0%) | `no counterpart, headings`, 16 units, 0.5% | the same |
| second reading of the fleet | 97.2% (3307 of 3404) | 97.2% (3310 of 3404) |
| with the fleet-disagreement units counted too | 97.0% (3322 of 3424) | 97.1% (3325 of 3424) |
| with the unfinished-sweep units counted too | 97.1% (3358 of 3458) | 97.2% (3361 of 3458) |
| the fleet's agreement with itself on these units | 99.4% (3402 of 3424) | the same |

No class is above 1% of units, so none is judged unit by unit; the raw misses are in `held-out/<build>/devtools-linux/misses.json`. All 40 pages have a step plan and were read under it. `silent_readings.py` lists no page.

## The units set aside

4607 units, the same in both builds (`set-aside.md`, `set-aside.json`, `coverage.json`): menus or disclosures the fleet's walk left open, 22 pages, by far the largest (A11-808 is merged and not on the fleet); a consent banner in a different state on the two sides, 3 pages; sweeps unfinished at a deadline, 2 pages; units the fleet's two captures disagree on.

## Pages in and out

600 candidates, 447 answered the same twice, 120 passed the DOM test, 100 the frozen gate, 98 the page check, 56 chosen and frozen (`selection.md`). Capture: 8 pages out because the two passes recorded different window titles (A11-801), one because its Tab walk hit the safety limit in both jobs (18823); 8 reserves took the exam places and one reserve was passed over: **40 pages in the exam** (`substitutions.json`, `boxes.md`).

## macOS (live pages, CI), read by A11-828

Read after the Linux figure, with the same Foresay and scorer (`480ee91`; scored from a checkout of `6da2721`). Run B, [50970096071](https://github.com/a11ign/announcement-emulator/actions/runs/50970096071), all 8 shards read on their first attempt. The runners cannot reach the frozen copies, so these are the **live** pages, read at least an hour after the fleet's capture ended: part of any gap from Linux is the pages changing, and this table does not say how much.

| | build 160.0.8195.19 (Playwright 1.66.0) | build 159.0.8154.6 (1.65.2) |
|---|---|---|
| figure, on counts | **94.3%** (2938 of 3115) | **94.0%** (3010 of 3201) |
| 95% interval, 10,000 resamples of pages, seed 20261222 | 91.6% to 96.9% | 91.4% to 96.5% |
| pages compared / in the exam | 35 / 40 (5 `other page state`) | 36 / 40 (4 `other page state`) |
| **coverage**: units in the figure of all the fleet's units (`coverage-macos.json`) | **38.9%** (3115 of 8009) | **40.0%** (3201 of 8009) |
| with every unit left out counted as missed | 36.7% | 37.6% |
| largest class (bar: none above 2.0%) | `unexplained, stops`, 24 units, 0.8% | the same, 24 units, 0.7% |
| second reading of the fleet | 94.3% (2940 of 3117) | 94.0% (3012 of 3203) |
| reading (UTC, 2026-12-22) | 04:15:32 to 04:30:56 | 04:20:09 to 04:29:45 |

No class is above 2% of units. The raw misses are in `held-out/<build>/devtools-macos/misses.json`, and `bars.txt` and `causes.txt` now hold the macOS pages too. The set-aside patterns (`set-aside.json`) account for the Linux readings only.

### A second macOS reading (run C)

Run [50983905054](https://github.com/a11ign/announcement-emulator/actions/runs/50983905054), the same Foresay commit and pages, scored whole. GitHub gave no runner to 4 of its 8 shards, then to 3, and all 8 were read on the third attempt, with `macos_shards.py refill`; the shards already read kept their start times. No shard of one run is put with another's.

| | build 160.0.8195.19 | build 159.0.8154.6 |
|---|---|---|
| figure, on counts (run B in brackets) | 94.0% (2916 of 3103) [94.3%] | 93.6% (2917 of 3115) [94.0%] |
| 95% interval | 91.4% to 96.4% | 90.9% to 96.2% |
| pages compared / in the exam | 34 / 40 | 35 / 40 |
| coverage | 38.7% (3103 of 8009) | 38.9% (3115 of 8009) |
| second reading of the fleet | 94.0% (2918 of 3105) | 93.6% (2919 of 3117) |
| reading (UTC), all attempts | 05:52:43 to 06:43:42 | 06:07:26 to 06:43:39 |

Its counts are in `held-out/<build>/devtools-macos/page-counts-run-c.json`. The other files there are run B's.

**Run A, not scored.** Run [50967106739](https://github.com/a11ign/announcement-emulator/actions/runs/50967106739) (started when #218 merged) was to give this figure. It read 6 of its 8 shards and lost `159.0.8154.6` 2 and 4. GitHub accepted the re-run of those two at 04:15:36Z and then would neither queue it nor cancel it (cancel: "the run is completed"; force-cancel: "has not yet queued"). Runs are never mixed, so it stays unscored and the figure is run B's (50970096071), above ([A11-828, Decisions](https://linear.app/a11ign/issue/A11-828/the-macos-readings-have-failed-in-exams-5-and-6-because-jobs-never-got)).

**Why the earlier runs lost shards.** GitHub drops a queued macOS job it has no runner for after about 15 minutes ("The job was not acquired by Runner of type hosted"). It was not the number of jobs: the workflow already ran at most 5 at once in every run that lost one. A lost shard is now asked for again with `agreement/macos_shards.py`. Run 50959646959 (with #218) lost 5 of its 8 shards this way. (The last comment line of `macos-run.txt`, which started run C, gives a purpose that was then dropped: run C is the second reading above, and fills nothing in run A. It is left as it is because any change to that file starts another reading.)
