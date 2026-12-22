# Production exam 6: 40 fresh pages on worker 0.23.11 (A11-824)

**Verdict (Linux frozen): the 90% bar and the 2% class bar are both met, but the figure covers less than half of what the fleet said: Foresay reads 97.1% (build 160.0.8195.19) and 97.2% (build 159.0.8154.6) of the units compared, on 37 pages, and those are 3402 of the fleet's 8009 units (coverage 42.5%) on the exam's 40 pages.**
**The macOS readings were not measured** (below). The figure is reported as it is scored: no Foresay, scorer or worker change was made, and no page was dropped after a reading started.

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

## macOS (live pages, CI): not measured, for either build

Run 50959646959: 5 of its 8 shards were cancelled after about 15 to 30 minutes without finishing (no runner), 3 succeeded. Neither build had all four shards, and there was no time within the 3 hour limit for a re-run. No macOS figure is estimated. Workflow change in this pull request: the macOS reading now opens each page's live address (it had opened the server's placeholder address for exam 5 on).
