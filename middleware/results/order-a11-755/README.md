# A11-755: a Tab stop that is out of place is an `order` unit, one per moved stop

`measure.compare` now scores the `stops` channel with `stop_order` (`middleware/agreement/measure.py`): a stop that is on both sides but out of place is one unit of the class `order` for each stop that moved, and not a miss. It is not agreed, so it stays in the figure as a difference, in its own class. Counts only (ADR 0047). Figures published before A11-755 keep the figures they were measured with.

The rule: in-order pairs come from A11-745's exact matching; an oracle stop it leaves out is paired with the nearest free predicted stop of the same exact phrase (earlier on a tie); the stop it was exchanged with, which the matching keeps and so hides, is out of place as well (the stop that stood just after the moved one among the in-place stops of one list and stands just before it in the other, or the other way round). A stop that did not move is never an order unit, whatever moved around it, and a stop that stands at the same index on both sides is agreed even where the matching left it out (the ticket's Decisions, Owner, 2026-12-20). Counts: a swap of two stops 2, one stop moved anywhere 1, a block of k moved past at least k stops k (a block moved past fewer stops counts the stops it passed, the smaller side), a permutation inside n places at most n, one missing or extra stop 1 miss and 0 `order`.

Columns: **published** (as the pass or exam was published), **main** (`origin/main` at `92d4e84`, A11-745 in: the base of this branch), **after** (this branch). Command, for each pass and build: `measure.py --include-unstable --tolerate-census --fleet work/<set>/records --passive report-<build>.json --pages dev-pages.json`, run through `atomaut budget run --name=a11-755-rescore`, output to the scratchpad; the two trees were `origin/main` (a `git worktree`) and this branch. Nothing under `dev-loop/` or `production-exam-4/` was written.

## 18111, both browser runs (Chromium 159.0.8154.6, a740-7 against a740-8)

`--passive` given both reports, 148 `stops` units in the walk, the `passive-vs-passive` rows:

| | non-agreed units | by class |
|---|---|---|
| main | 2 | `no counterpart` 2 |
| after | 2 | `order` 2 |

**Pass: 2 is at most 12, and all of them are `order`.** On main the exact matching had already cut the 50 units pass-2.md names to 2 (A11-745); this change names what is left: the stops moved, not missing. The two runs differ in 2 stops here, not in the 12 places pass-2.md counts: the exact matching agrees on the rest. The unit tests permute 12 places (58 to 69) of a 156-stop walk over 200 seeds and give at most 12 `order` units and no other class.

18111 `stops` against the fleet, per pass and build (non-agreed units by class):

| pass, build | main | after |
|---|---|---|
| a740-7, 159 | `unexplained` 1, `no counterpart` 2 | same |
| a740-7, 160 | `unexplained` 1, `no counterpart` 2 | same |
| a740-8, 159 | `unexplained` 1, `no counterpart` 4 | `unexplained` 1, `order` 2, `no counterpart` 2 |
| a740-8, 160 | `unexplained` 1, `no counterpart` 4 | `unexplained` 1, `order` 2, `no counterpart` 2 |

## A11-740's dev passes a740-7 and a740-8, 64 pages, 7671 units

Agreed units (the figure), by build:

| pass, build | published | main | after |
|---|---|---|---|
| a740-7, 159 | 7458 (97.22%) | 7482 (97.53%) | 7482 (97.53%) |
| a740-7, 160 | 7475 (97.44%) | 7476 (97.46%) | 7475 (97.45%) |
| a740-8, 159 | 7377 (96.17%) | 7439 (96.98%) | 7439 (96.98%) |
| a740-8, 160 | 7471 (97.39%) | 7471 (97.40%) | 7470 (97.38%) |

Gap between a740-7 and a740-8 on 159: published 1.05 points (81 units), main 0.56 (43 units), after 0.56 (43 units).

Non-agreed units by class:

| pass, build | main | after |
|---|---|---|
| a740-7, 159 | `unexplained` 111, `no counterpart` 71, `language` 4, `history` 3 | `unexplained` 109, `no counterpart` 51, `order` 22, `language` 4, `history` 3 |
| a740-7, 160 | `unexplained` 118, `no counterpart` 70, `language` 4, `history` 3 | `unexplained` 117, `no counterpart` 53, `order` 19, `language` 4, `history` 3 |
| a740-8, 159 | `unexplained` 127, `no counterpart` 98, `language` 4, `history` 3 | `unexplained` 123, `no counterpart` 57, `order` 45, `language` 4, `history` 3 |
| a740-8, 160 | `unexplained` 108, `no counterpart` 85, `language` 4, `history` 3 | `unexplained` 106, `no counterpart` 56, `order` 32, `language` 4, `history` 3 |

The figure falls by 0 to 2 units (7482/7439 on 159 unchanged, 7475 and 7470 on 160 against 7476 and 7471) because the second stop of a swap, which the exact matching still agreed, is now `order` (the other of the pair was already a miss). Most `order` units were `no counterpart` misses (a stop the matching left out, with nothing standing in its place), which now say what they are. The published column's classes (`chromium build, stops` 67 and 111 on 159) are `compare_builds.py`'s causes and are not re-run here (they need both builds' second readings); the published figure is not comparable to main for the reasons A11-745's README gives.

## Exam 4 (`production-exam-4`, from its kept readings, not tuned)

`EXAM=production-exam-4 production_exam.sh score middleware/results/production-exam-4/frozen-pages.json`, run on a copy of the kept readings and records in the scratchpad (the host's `score/` was not touched). The live Linux reading is not kept, so only the frozen Linux and the macOS sides were scored. Units are `fleet-vs-passive` rows; the figure is as `bars.txt` reads it (without `fleet-differs`).

| build, side | published | main | after |
|---|---|---|---|
| 160, Linux frozen | 92.8% (2140 of 2307) | 92.9% (2179 of 2345) | 92.9% (2179 of 2345) |
| 159, Linux frozen | 92.8% (2141 of 2307) | 93.0% (2180 of 2345) | 93.0% (2180 of 2345) |
| 160, macOS | 79.8% (1648 of 2066) | 82.4% (1734 of 2104) | 82.4% (1734 of 2104) |
| 159, macOS | 82.6% (1707 of 2066) | 82.1% (1728 of 2104) | 82.1% (1728 of 2104) |

(Main and after read the same kept records and agree with each other on every row. Both differ from the published column in their units, 2345 against 2307 on Linux and 2104 against 2066 on macOS: this ticket does not explain that difference, which is present before the change, in the main column.)

Non-agreed units by class:

| build, side | main | after |
|---|---|---|
| 160, Linux frozen | `unexplained` 83, `no counterpart` 82, `history` 1 | `unexplained` 78, `no counterpart` 82, `order` 5, `history` 1 |
| 159, Linux frozen | `no counterpart` 83, `unexplained` 81, `history` 1 | `no counterpart` 83, `unexplained` 79, `order` 2, `history` 1 |
| 160, macOS | `unexplained` 240, `no counterpart` 130 | same |
| 159, macOS | `unexplained` 248, `no counterpart` 128 | same |

**The exam figure did not move**, so nothing was tuned: no unit changed between agreed and missed. What moved is the class of 5 (160) and 2 (159) Linux units, all `stops`, which were `unexplained` misses and are `order`: on 160 they are five stops of one page (`capture-host:18439`), on 159 two stops of `capture-host:18414`. No macOS unit is an order unit.

## Not done

- `units.sh build` (the table of units, `units/`, held by A11-742) reads the scored report and refuses it once a stop is `order`: "the report is not the one that was scored: http://capture-host:18416/ stops 9 was scored with other words". It is not part of this ticket's paths; `units/` needs to learn `order` (written as a found-on-path).
- `reading_diff.py causes`, `tab_stop_causes.py` and the `chromium build` count of `compare_builds.py` are not re-run (A11-740's, out of scope).
- `compare_devtools.py` (frozen) has no `order` cause: nothing reads it for the figures.
