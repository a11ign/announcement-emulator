# A11-738 pass 1: the leaf sweeps walk as the fleet's protocol 32 walks them

Counts and kinds only (ADR 0047). A DEVELOPMENT figure on SEEN pages, never the production figure; the exam's figure is reported beside it and is no longer a held-out figure (see the exam below).

## The cause

The fleet changed its four leaf sweeps (headings, form fields, graphics, links) at capture protocol 30 (A11-695, `screenreader-worker` `src/sweep-walk-plan.ts`, `src/capture-probes.ts` `walkSweep`): `Control+End`, one walk backwards, then `tail` (`Control+End`, one unrecorded step back, then forward), `fromTop` (when the backward walk hit its cap) or `fromHere` (a sweep that activates what it reads, which is the form field sweep). A backward walk whose first step is silent with nothing found is tried once more after Escape and `Control+End`. The containers (landmarks, lists, frames) keep their walks. Foresay's sweep went back from where the read-through ended and then forward over the whole page, so its rows came in another order and its phrases carried the containers that a forward walk enters (`Footer menu, navigation landmark, ... link`) where the fleet's backward walk from the end, already inside the footer, does not say them.

`q3/sweep.py` now has the fleet's walk (`walk_sweep`, `forward_walk_after`, `should_recover_silence`), used by the middleware's sweeper through `structure_sweep(..., leaf_walks=True)`. The q3 tools keep the old walk, which is the default. The sweeper's record gains `walks` per type (`forward`, `anchored`, `prevStop`, `nextStop`, the phrases they ended on, `silentRecovery`), the fields of the capture's own sweep mark.

## The reading

`dev_loop.sh <out> --pass a738-1 --primary-only --record`, both builds, 4 workers (the memory the host had free), 23 min 56 s, no process killed. The before is A11-669's reading of the same package on the same pages (`../../frozen-pages-1920x1080-steady/figures.json`): same 60 compared pages, same 7671 units.

| build | before | after |
|---|---|---|
| Chromium 160.0.8195.19 | 85.95% (6593 of 7671) | **97.18%** (7455 of 7671) |
| Chromium 159.0.8154.6 | 85.87% (6587 of 7671) | **97.52%** (7481 of 7671) |

Classes before and after (units; the same on both builds unless two numbers are given):

| class | before | after |
|---|---|---|
| `no counterpart, links` | 554 (7.2%) | 1 |
| `no counterpart, graphics` | 111 | 1 |
| `no counterpart, headings` | 111 | none listed (`unexplained, headings` 3, `history, headings` 2, and on 160 `chromium build, headings` 23, 22 of them on 18112) |
| `no counterpart, formFields` | 105-109 | 8 (159), 9 (160) |

Classes over 1.5%: none (before: `links`, `graphics`, `headings`, `formFields`). The largest class left is `unexplained, stops` at 61 units (0.8%), which the walk of Tab stops owns and not the sweeps (the next in line are `no counterpart, typed` 18, `no counterpart, stops` 14, `no counterpart, landmarks` 12, `unexplained, landmarks` 12). The dev target of the ticket (at least 93% with no class over 1.5%) is met by this one pass; the loop goes on by its stop rule.

The three pages the ticket leaves out: 18143 and 18321 are in no file of the scored pass (`grep -c` of each port over the scored `misses.json` and `rates.json` prints 0), and 18115 is read but has no fleet record, so it is compared in neither build (60 of 64 pages compared).

## What the test fixtures say about the model

- The element under the caret at `Control+End` is not reached by the backward walk. Of the links, the tail step reaches it when there is another link before it; a lone graphic or form field that is the last element of a page is therefore not in the fleet's list either, and Foresay's no longer is (`test_scrolled_top_link`, `test_partial_load_sweep`, `test_aria_hidden`). The records agree: the pass has one `no counterpart, graphics` unit, and `no counterpart, formFields` is 8 to 9 units on 4 pages.
- A form field sweep lists some buttons twice (`Yes, button`, then `main landmark, ..., Yes, button`), as the fleet's does: its forward walk from the top of the page enters the group the backward walk had already left.

## The sharded pass

This pass ran with 4 workers and took 24 min for both builds. `dev_loop.sh` takes `SHARDS=<n>` from here on (the Owner's direction of this run): the pages are dealt into n runs of one worker each, read side by side, each in a copy of the project, and every later pass of this loop runs with `SHARDS=8`.

## The links on the six pages with the most `no counterpart, links` before

Foresay's `links` list (Chromium 160, the load sweep) against each of the fleet's two passes of the page, from `fleet-records.tar.gz`, row by row in order (counts and agreement only):

| page | links, Foresay | links, fleet (pass 1, pass 2) | rows equal in order with each pass | the fleet's `forward`, `prevStop`, `nextStop` (both passes) | Foresay's three marks, read by `sweep_marks.py` (builds 160 and 159) |
|---|---|---|---|---|---|
| 18182 | 90 | 90, 90 | 90, 90 | `tail`, `exhausted`, `exhausted` | equal on both passes, both builds |
| 18158 | 73 | 73, 73 | 73, 73 | `tail`, `exhausted`, `exhausted` | equal on both passes, both builds |
| 18142 | 75 | 75, 75 | 75, 75 | `tail`, `exhausted`, `exhausted` | equal on both passes, both builds |
| 18106 | 53 | 53, 53 | 51, 51 | `tail`, `exhausted`, `exhausted` | equal on both passes, both builds |
| 18145 | 84 | 84, 84 | 82, 84 | `tail`, `exhausted`, `exhausted` | equal on both passes, both builds |
| 18104 | 46 | 46, 46 | 45, 45 | `tail`, `exhausted`, `exhausted` | equal on both passes, both builds |

Foresay's own marks are in the report's records (`walks` of each `sweep` record; the reporter's table keeps the lists and the stops only). `middleware/agreement/sweep_marks.py` reads them and compares `forward`, `prevStop` and `nextStop` of each leaf sweep (heading, form field, graphic, link) of Foresay's load sweep with the fleet's mark of each of its two passes, printing no phrase. On pass a738-2's readings (the same package as pass 1), both builds, the six pages above: **all 12 page-passes equal on all four sweeps and all three fields, on 160 and on 159** (the exit code is 1 where one differs, or where a reading has no `walks`, as the base's has not). `forward` is `tail` for heading, graphic and link and `fromHere` for the form field on each page, as the fleet's. The rows that differ on 18106, 18145 and 18104 are 1 to 2 of each page's list.

## The exam's pages, read once (8 shards)

`production_exam.sh read frozen <build>` with `SHARDS=8` over the third exam's 24 pages, on the steadier records of A11-669 (`EXAM=production-exam-3`, `FROZEN_HOME=~/.local/share/a11ign/production-exam-3-steady`), both builds, with this branch's package; each build took about 2 minutes. 18321 (The Nation, a JS dialog) is left out as A11-669 left it, which leaves its 19 pages and its 2277 units. **The exam's pages are now seen by this loop: this figure is no longer a held-out figure**, and it goes in no `supported-versions.json` or middleware README.

| build | A11-669's reading, same package without this change | this branch |
|---|---|---|
| Chromium 160.0.8195.19 | 77.5% (1764 of 2277) | **95.2%** (2167 of 2277) |
| Chromium 159.0.8154.6 | 77.6% (1767 of 2277) | **95.2%** (2168 of 2277) |

What is left on the exam is not the sweeps: `chromium build, stops` 144 units over both builds, 136 of them on 18317 (shopbop.com: the stop 'Pinko, link, focused, linked' against 'Pinko, link, focused, invisible, linked' and a stop with no speech), `unexplained, stops` 23, `unexplained, landmarks` 14, `history, links` 8. The exam's `no counterpart, links`, `graphics` and `headings` classes are no longer among its misses. The exam's `no counterpart, stops` class of the ticket (70 units, 3.1%) is not in the list of misses of this reading either (the exam page 18317's units are `chromium build, stops`, a difference of the page's two builds).

## The same code read again with `SHARDS=8` (pass a738-2: no fix, a check of the shards)

`SHARDS=8 dev_loop.sh <out> --pass a738-2 --primary-only --no-build --record`, both builds, 8 workers (one to a shard), **11 min 13 s** for both builds (24 min before), exit 0, no process killed. The package is the one of pass 1: Chromium 160 96.9% (7431 of 7671), Chromium 159 97.1% (7445 of 7671), against 97.2% and 97.5% read with 4 workers. The reading differs by 0.3 to 0.4 points between two readings of one package, which is the loop's own band (the keep rule's 0.3-point rule applies to a fix that lands near it). It is not a fix and no row of the table counts it as a pass.
