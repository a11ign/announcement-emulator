# A11-687: round 3's held-out pages, read again on `main`: no page times out

On 2026-12-15 the corpus walk timed out at 180 s on six of round 3's 32 pages in all three of A11-619's runs, and on a seventh in two. Read again on `main` (68ec44e), three runs side by side as the ticket names, **no test of the 96 timed out**. The slowest took 44.4 s. No code changes: the cause was the unbounded `field.click()` that A11-647 (#114) bounded on 2026-12-17.

Counts and tables only: the reports hold third parties' speech and stay on the host, under `~/.local/share/a11ign/dev-loop/a11-687/A/` (ADR 0047).

## Conditions

- `main` at 68ec44e, `middleware/sample-suite`, the `corpus` project with `playwright.config.ts` (the middleware), `CORPUS_PAGES=results/agreement-round-3/held-out-pages.json` (32 pages).
- Playwright 1.66.0, Chromium 160.0.8195.19, `ANNOUNCEMENT_EMULATOR_TREE=devtools`, `ANNOUNCEMENT_EMULATOR_REPORT_FOCUS=1`, 2 workers a run.
- Package, bundle and project built from this tree in a scratch folder, not in the dev loop's projects. The dev loop's reading lock was held for the whole measurement.
- **Three runs side by side** (6 workers), started 00:10:57 UTC, finished 00:20:23 to 00:21:53, so 9.4 to 10.9 min each.
- `agent-org budget` gave 10 jobs and 10.0 GB (11.7 GB free at the start, 0 of 16 cores left). The dev loop sizes a worker at 4 GB, which would be 24 GB for six, so this is the heaviest the host allowed, not the dev loop's own sizing. No worker was killed.
- Phases B (one run alone) and C (no middleware) were not run: the plan's stop rule says that when the heaviest condition has no timeout, a lighter one cannot have one.

## Result

| | run 1 | run 2 | run 3 |
|---|---|---|---|
| passed | 31 | 31 | 31 |
| failed | 1 | 1 | 1 |
| timed out | 0 | 0 | 0 |

The one failure in each run is worldtimebuddy.com (below), a `toHaveValue` failure at about 38 s, not a timeout.

## The seven pages

2026-12-15 is from A11-619's PR (#81): `timed out` at 180 s. Now: three runs, status and duration in seconds. `ended` is the test's own walk (`cycled`: the first three stops came round on the way; the walk still goes to 150). Stops: the walk's non-empty stops of 150. Field: `test-field.json` `reached` (the click's 10 s bound ran out on every page, then `focus()`). Predicted: the runtime's predicted events caused by a focus move.

| page | 2026-12-15 | now, 3 runs | `ended` | stops | field | predicted (focus) |
|---|---|---|---|---|---|---|
| marksandspencer.com | timed out, 3 of 3 | passed 43.4, 42.6, 44.4 | cycled | 150 | focused | 151, 152, 152 |
| target.com | timed out, 3 of 3 | passed 42.7, 42.3, 43.4 | cap | 150 | focused | 144, 144, 144 |
| nbcnews.com | timed out, 3 of 3 | passed 40.7, 40.8, 40.6 | cycled | 150 | focused | 150, 150, 146 |
| slashdot.org | timed out, 3 of 3 | passed 32.9, 32.5, 33.0 | cap | 150 | focused | 151, 151, 151 |
| techcrunch.com | timed out, 3 of 3 | passed 40.9, 42.3, 43.5 | cap | 150 | focused | 145, 145, 145 |
| worldtimebuddy.com | timed out, 3 of 3 | **failed** 38.1, 37.8, 37.4 | cycled | 150 | unfocused | 154, 151, 150 |
| independent.co.uk | timed out, 2 of 3 | passed 34.2, 35.1, 34.0 | cap | 149 | focused | 152, 152, 152 |

## Where the time went

- Every one of the seven pages reached its field by `focus()` after the click's 10 s bound ran out (`clickMs` 10.0 s). The 2026-12-15 spec (fa51401) had no limit on that click, which is the cause A11-647 found on 11 dev pages. Each page's test now takes 33 to 44 s, of which 10 s is that click and 2.5 s the settle wait. The rest is the walk (150 presses with a 100 ms wait each, at least 15 s) and its evaluate calls; the walk was not timed separately here. This shows the old 180 s was a wait that is now bounded. It does not replay the old spec, which was not run.
- The time did not go to the runtime's reads or to the host's load: the same pages, with the middleware and six workers on the host, finish in 33 to 44 s.
- marksandspencer.com's 9 stops in 2026-12-15 were the walk's first lap, ended by the cycle rule A11-627 (#103) removed. It now walks 150 stops. The ticket's "the walk stops where the timeout cut it" does not hold.
- worldtimebuddy.com's failure is the second kind A11-647 names: the first visible field takes no focus (`unfocused`), the keys go elsewhere, and `toHaveValue` gives up after 5 s. It is not a timeout and is separate from this ticket.

## For A11-623

Predicted focus events against the test's own 149 to 150 stops, per page and run: shorter on target.com (144 of 150, 3 runs), techcrunch.com (145 of 150, 3 runs) and nbcnews.com in run 3 (146 of 150); at or above the stops on the other four pages and runs. Predicted events are counted per focus move and stops per Tab press, so they are not the same unit. Counts only: the cause belongs to A11-623.

## Decision

No timeout in the heaviest condition, so no code changes (plan section 2, first case). The `corpus` project's `timeout: 180_000` stays.
