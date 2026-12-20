# A11-761, pass 2: the lost focus moves read raw, and the walk's end (the fix and the baseline, both builds, read twice)

Counts, pages and kinds only (ADR 0047). Code: this pull request over `main` (c6856ae). `SHARDS=8`, `--primary-only --record`, 82 pages (60 development, 22 exam 4). Readings `a761-2a` (16 min 54 s) and `a761-2b` (17 min 15 s), the same code twice. The before is pass 1's reading a, replayed by `replay_pass.sh` with `main`'s predictor (it reproduces pass 1's figure to the unit: 9602 and 9555).

## What the raw records say of the "19 lost focus moves"

* Every page of a reading has one `lost` record, an `ignored` bare `span` (`notRendered`) at about 3 s. It is the walk's own start element (`sample-suite/tests/corpus/start.ts`, A11-718), not a move of the page. `tab_stop_causes.py` labelled a unit `lost focus move` when its page had any lost record and no other cause explained it, so the label counted that span. The real lost records are few: `no-node` 4 and `same-node` 2 on 160, 6 and 3 on 159 (pages 18114, 18118, 18124, 18133, 18176, 18182, 18149, 18427). Whether any of them is the cause of a unit that stays a miss is read in the next pass.
* The units under the label (dev set, 39 over both builds) were mostly one thing: **stop 149 had no counterpart** (11 pages on each build, plus 1 on exam 4). The fleet's 150 stops begin one stop after Foresay's first on those pages (18148: the fleet's first is `Search`, Foresay's `timeanddate dot com, Home page`; 18173: `Winter Sale Banner` and `Skip to content`), so the fleet's last stop is Foresay's 151st Tab and the walk ended at 150.

## What changed, and what it moved

* `walk.ts`: the walk goes 10 Tabs past the fleet's cap (`START_MARGIN`). Stops past what the fleet walked are in no figure (`measure.py`).
* `round2_records.py` `lost_by_page`: the walk's own start span (one record a page, `is_start_span`) is no lost record, so the label names real ones.

| | before (replay) | 2a | 2b |
|---|---|---|---|
| `no counterpart, stops`, dev, 160 / 159 | 13 / 12 | 3 / 3 | 3 / 3 |
| `no counterpart, stops`, exam 4, 160 / 159 | 15 / 15 | 14 / 14 | 14 / 14 |
| `past the end of the predicted walk`, dev, 160 / 159 | 2 / 3 | 0 / 0 | 0 / 0 |
| units at stop 149, dev, both builds | 11 | 0 | 0 |
| units labelled `lost focus move`, dev, 160 / 159 | 20 / 19 | 2 / 3 | not read |

## The figure

| | 160 before | 160 a | 160 b | 159 before | 159 a | 159 b |
|---|---|---|---|---|---|---|
| combined, 9,978 units | 96.2% (9602) | 95.8% (9559) | 95.9% (9565) | 95.8% (9555) | 95.9% (9568) | 95.8% (9556) |
| development, 7,671 | 97.4% (7473) | 97.1% (7449) | 97.3% (7466) | 97.2% (7454) | 97.3% (7463) | 97.3% (7461) |
| exam 4, 2,307 | 92.3% (2129) | 91.5% (2110) | 91.0% (2099) | 91.1% (2101) | 91.2% (2105) | 90.8% (2095) |

**The figure does not rise past the reading noise, and the keep rule's figure condition is not met on these readings.** The aimed units fall by 10 to 12 on the development set in all four readings (the two readings of the after code agree on them to the unit), and by 1 on exam 4. Other classes move by more than that between readings of the same code: `order, stops` on the development set was 67 and 50 on 160 and 52 and 56 on 159 (before: 45, 42), on pages that differ between a and b (18118, 18120 only in a); pass 1's own two readings differed by up to 1.3 points on exam 4. `no counterpart, formFields` rose from 10 to 15 on both builds in both readings, all on 18155: its load sweep read 25 form fields and not 27. Pass 1's reading b of 160 read 25 too, and the sweep is taken at 1.8 s, before the first Tab, so the longer walk does not reach it: a page-state race of the load sweep, which is Step 3's and Step 4's to read.

## The classes left (reading a, 160, both sets), the fleet's own units counted beside them

`order, stops` 74, `unexplained, stops` 56, `no counterpart, formFields` 40, `unexplained, links` 31, `no counterpart, graphics` 23, `chromium build, formFields` 23. Outside the figure, as in pass 1: 111 units `fleet-differs`, 2,009 units of unfinished sweeps. The real lost records (above) are 6 to 9 a reading.

## What the next pass does

`off screen on focus` (18146, 18117: 1 unit a build in dev on 18117; 18146's stops belong to `chromium build, stops` in this reading, so the plan's 5 are not a class now) is read raw, then Step 3's page-state rules, starting with the walk start (the same one-stop offset, read at the fleet's first Tab).
