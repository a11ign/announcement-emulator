# The development set on NVDA 2026.3.2 and worker 0.26.0, read by Foresay (A11-833)

Every figure here is a development figure on SEEN pages, never the production figure, and fills no evidence field (ADR 0047).

## The answer

**95.3% of the fleet's units are now in the figure; it was 55.1%.** The figure is 97.1% on Chromium 160 and 96.9% on 159; it was 98.3% and 98.5%.

| | Chromium 160.0.8195.19 | Chromium 159.0.8154.6 |
|---|---|---|
| figure, this capture | **97.1%** (25302 / 26059) | **96.9%** (25260 / 26059) |
| figure, baseline | 98.3% (14587 / 14846) | 98.5% (14619 / 14846) |
| coverage, this capture | **95.3%** (26059 / 27349) | **95.3%** (26059 / 27349) |
| coverage, baseline | 55.1% (14846 / 26927) | 55.1% (14846 / 26927) |
| pages compared, now / baseline | 121 / 119 | 121 / 119 |

**The figure fell because of the units that came in.** On the 118 pages compared both times, the lists that were already in the figure agree about as they did (the same on 160, 0.2 points lower on 159). The rest of those pages' units were never scored before, and they agree less:

| units of the 118 pages | 160 | 159 |
|---|---|---|
| lists in the baseline's figure: baseline | 98.3% (14572 / 14831) | 98.5% (14604 / 14831) |
| the same lists now | 98.3% (14672 / 14931) | 98.3% (14680 / 14931) |
| lists that were outside the figure, now in it | 95.3% (9986 / 10473) | 94.8% (9933 / 10473) |

The worker, NVDA and Foresay's bundle all changed between the two readings, so this shows where the misses are and not which change moved them.

The baseline is the pass `a809-4s` ([`closing.md`](../dev-loop/a11-809/closing.md)). The ticket quotes it as 98.4% and 98.2%; `closing.md`'s counts give 98.5% and 98.3%, which are used here.

## By set

| set | figure 160 | figure 159 | coverage, both builds | pages | baseline: 160 / 159, coverage, pages |
|---|---|---|---|---|---|
| development | 97.0% (12554 / 12940) | 96.4% (12478 / 12940) | 97.0% (12940 / 13334) | 61 | 98.2% / 98.4%, 55.4% (7671 / 13854), 60 |
| exam 4 | 97.5% (4912 / 5038) | 97.7% (4920 / 5038) | 99.2% (5038 / 5078) | 25 | 98.8% / 98.9%, 47.2% (2412 / 5107), 24 |
| exam 5 | 97.0% (7836 / 8081) | 97.3% (7862 / 8081) | 90.4% (8081 / 8937) | 35 | 98.1% / 98.4%, 59.8% (4763 / 7966), 35 |

**The pages compared in both captures** (118):

| | 160 | 159 | coverage |
|---|---|---|---|
| baseline | 98.3% (14572 / 14831) | 98.5% (14604 / 14831) | 57.3% (14831 / 25885) |
| this capture | 97.1% (24658 / 25404) | 96.9% (24613 / 25404) | 98.8% (25404 / 25714) |

**The fleet's total** is 27349 units; it was 26927. Three pages came in (18100, 18115 and 18500: 655 units) and one went out (18129: 132). The other 122 pages hold 26694 units, and held 26795.

## With and without 18115 and 18149

The ticket's Decisions ask for both, because these two pages were captured again in frozen-page mode. **18149 failed there too and is in neither line, so the two lines differ by 18115 alone.** Neither page had units in the baseline. "Without" still holds other pages the baseline lacked (18100, 18500), so the like-for-like comparison is the table of the 118 pages above.

| | figure 160 | figure 159 | coverage |
|---|---|---|---|
| with | 97.1% (25302 / 26059) | 96.9% (25260 / 26059) | 95.3% (26059 / 27349) |
| without | 97.1% (25009 / 25757) | 96.9% (24964 / 25757) | 95.2% (25757 / 27047) |

## Classes over 1% of the units

**None**, on either build. The largest in `dev-figure.json` is `no counterpart, stops`: 127 units, 0.49%; 95 of them are on one page, 18112. (That file counts a miss only one build makes under `chromium build`. With those put back in their own class the largest is `unexplained, stops`: 168 units, 0.64%, on 160 and 156, 0.60%, on 159.)

18112 alone holds 139 of the 757 misses on 160 and 217 of the 799 on 159. Of these 125 and 127 are stops: the fleet's Tab walk goes through a menu's links that Foresay's does not. The other 90 on 159, mostly links (41) and graphics (38), have another cause, not looked into.

## What is still outside the figure

1290 units (4.7%), the same in both builds. [`set-aside.md`](set-aside.md) has each cause with its owner and the raw examples.

| cause | units | pages | of all units | baseline | whose the fix is |
|---|---|---|---|---|---|
| The consent banner was gone for the fleet and open for Foresay | 677 | 3 | 2.5% | 596 | workers (not established) |
| The consent banner was open for the fleet and gone for Foresay | 276 | 1 | 1.0% | 287 | page snapshots (not established) |
| The fleet's two captures were told different things | 254 | 24 | 0.9% | 109 | page snapshots (not established) |
| Foresay's test did not finish its walk of the page | 44 | 4 | 0.2% | 43 (46 on 159) | Foresay (not established) |
| The fleet's sweep ran out of time (graphics) | 39 | 2 | 0.1% | 2145, all lists | workers (not established) |
| A menu or disclosure the fleet left open | 0 | 0 | 0% | 8901 (8898 on 159) | workers: **fixed**, A11-808 |

The fleet's own differences grew partly because more units can be compared at all: 254 beside 26059 in the figure, where it was 109 beside 14846. The rate rose too, from 0.7% to 1.0%.

### Pages with no units

These hold no units in the 27349, so the coverage above does not show them.

| page | reason | whose |
|---|---|---|
| 18129 (fda.gov) | both captures failed on a dialog; never repeated, as the ticket decided. The baseline had 132 units of it, 15 in the figure | page snapshots: repaired by A11-838 after this capture |
| 18149 (regex101.com) | failed in ordinary mode (the copy left for its live address) and in frozen-page mode (a `beforeunload` dialog) | page snapshots: repaired by A11-838 after this capture |
| 18505 (exam 4) | the fleet has it whole; Foresay's test ended on a navigation, as it did in the baseline reading | Foresay (not established) |
| 18527 (exam 4) | the fleet has it whole; the browser crashed as Foresay opened the page, on both builds. The baseline reading opened it | not established; Foresay is likeliest |

18143 (euronews.com) is not in the scored list, as in the baseline, and both its captures failed on a dialog. A11-838 repaired it too.

**18505, 2026-12-24 (A11-919):** the row above is answered. The page moves on at load, by a meta refresh, to another address of the same server. Its copy is now served as the page it goes on to, its two records are captured again, and Foresay reads it in both builds ([write-up](../dev-loop/a11-919/README.md)). The figures on this page are unchanged.

By the fleet's report on itself, 18505 holds 205 units and 18527 holds 317. Counted as left out, they would make coverage about 93.5%. That report counts units a little differently from the scorer.

## What A11-808 recovered: menus left open

The 48 pages with units set aside for a menu left open:

| | baseline | now |
|---|---|---|
| captures that read `leftOpen: []` | 0 pages | 47 pages; the other, 18129, has no capture |
| pages compared with nothing set aside | 0 | 36 |
| units in the figure | 1151 of 10156 | **9909 of 10024** |
| of those, agreed (160 / 159) | 1132 / 1132 | 9426 / 9371 |

What holds the other 11 back: `fleet-differs` on 10 pages (114 units, 91 of them on 18634), and one unit on 18506 that Foresay's test did not reach.

**A11-808 predicted that 13 of exam 5's 16 set-aside pages would be compared, and 13 are.** They are the 13 that had a menu left open: 3198 of 3290 units in the figure, where it was 343 of 2916. The other three (18628, 18660, 18663) are the consent-banner pages above.

## What A11-810 recovered: the first element of a list

A sweep that stops on its step budget going back starts again from the top. The worker now reads the element it lands on there. First captures only:

| list | `read` | `notFirst` | `unknown` |
|---|---|---|---|
| links | 72 | 27 | 0 |
| headings | 1 | 50 | 0 |
| graphics | 3 | 21 | 0 |

A `read` is a first element that the walk from the top used to miss, unless the walk back had already listed it: that is so on 18112 and 18155. **70 of these new rows are in the figure, and only 1 agrees.** Of the 76 marks, the other six are those two, two on the banner page 18116, and two on pages with no scored rows (18129, 18505). `first_elements.py` counts them; it cannot tell 18112's case, so it prints 2 that agree.

**Why:** Foresay makes the older walk. `sweep_plans.py` gives it the record's `forward` and not its `head`, and `q3/sweep.py` goes to the top and presses the next key without reading the element there. So most of these elements, usually the page's skip link, are missing from its list. That is Foresay's to fix. The 69 misses are 0.26% of the units; three of them are the browser's own image-description prompt, which the fleet heard there.

A11-810 does not make a sweep finish, so none of the change in "ran out of time" is credited to it.

## How it was read

* **Records:** [development](../frozen-pages-1920x1080-nvda-2026-3-2), [exam 4](../production-exam-4-nvda-2026-3-2), [exam 5](../production-exam-5-nvda-2026-3-2). Their READMEs gave the jobs, versions, gap list and the fleet's agreement with itself of these captures at commit `397db0ca`; since A11-1198 those folders hold our own reader's captures.
* **Foresay:** `main` at f3bd4a7 with #223 (A11-832, the NVDA 2026.3.2 bundle) merged in at 3a839e14. `middleware/agreement/` was `main`'s, unchanged. #223 has merged since.
* **The reading:** `dev_loop.sh <out> --pass a833-1 --primary-only --record`, one reading of each build, 115 min. The run was leased 8 jobs, but the script was told 1 when it asked again, so it read in batches with up to 3 workers and not in 8 shards. The baseline read 160 in shards and 159 in batches.
* **Checks:** `silent_readings.py` lists none of the 252 page readings. `time_stops.py` finds no list and no reading that ended on `deadline`, and no sweep given up on, in 294 sweeps. No process was killed for memory.
* **Counts:** `coverage.json` is `set_aside.py coverage`; `causes.py` names the cause of each unit left out; `pages.py show pages.json` prints the comparisons by set, with and without 18115, on the pages compared both times, and by whether the list was in the figure before; `first_elements.py` counts what A11-810 recovered.
