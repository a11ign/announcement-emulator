# Round three of the agreement (A11-612): held-out, after round two's fixes

**The 90% bar is not met on any of the four listed readings** (56.1% to 64.3%, first run); **the 2% class bar is not met** (the largest class, `no load sweep was made of the page`, is 18.8% of Chromium 160 macOS's units, on `ucla.edu`, `ucas.com`, `nsw.gov.au` and `noaa.gov`); **14 to 17 of 32 pages were compared** on a listed reading, so the 20-page bar is not met either; and the figure moved by up to 13.9 points between the two runs of one build, so the spread bar is not met on two of four readings.
Every one of those is a measured prediction: advisory, never evidence (ADR 0047). There is still **no gate** (A11-228); this is the first held-out figure after A11-606 to A11-611.

Foresay's predicted speech against the fleet's NVDA, per unit, on **32 held-out pages** (`held-out-pages.json`), measured 2026-12-15 (captures 12:59Z to 13:54Z, passive runs 12:57Z to 14:08Z) with Playwright 1.66.0 (Chromium `160.0.8195.19`) and
1.65.2 (`159.0.8154.6`) against Edge 156.0.4314.42 and NVDA 2026.1.1 (`boxes.md`). The method is `rule.md`, frozen before the first capture (`freeze.json`, commit `93a1fb70fc`, 2026-12-15T12:55:14Z), **and the freeze moved once afterwards** (below).

## The bars, as `round2_records.py bars` prints them

```
160.0.8195.19 devtools-linux:
  figure: 2210 of 3845 units = 57.5% against 90%: not met
  class: 7 classes above 2% of 3845 units; largest class `no load sweep was made of the page`, 459 units = 11.9% of the units, on https://www.ucla.edu/ (318), https://www.ucas.com/ (141); against 2%: not met
    over 2%: `no load sweep was made of the page` 459 units = 11.9%, on https://www.ucla.edu/ (318), https://www.ucas.com/ (141)
    over 2%: `no counterpart, links` 133 units = 3.5%, on https://www.target.com/ (43), https://www.walmart.com/ (36), https://www.noaa.gov/ (32), https://www.epa.gov/ (21), https://www.independent.co.uk/ (1)
    over 2%: `past the end of the predicted walk, the test finished` 130 units = 3.4%, on https://www.nsw.gov.au/ (79), https://www.ucas.com/ (42), https://www.walmart.com/ (9)
    over 2%: `unexplained, stops` 125 units = 3.3%, on https://www.independent.co.uk/ (86), https://www.ucas.com/ (13), https://www.healthcare.gov/ (5), https://www.noaa.gov/ (4), https://www.walmart.com/ (4), and 5 more
    over 2%: `no counterpart, formFields` 121 units = 3.1%, on https://www.costco.com/ (54), https://www.target.com/ (39), https://www.sydney.edu.au/ (14), https://www.justice.gov/ (6), https://www.walmart.com/ (5), and 2 more
    over 2%: `page moved, stops` 113 units = 2.9%, on https://www.healthcare.gov/ (84), https://www.walmart.com/ (22), https://www.justice.gov/ (4), https://www.nsw.gov.au/ (2), https://www.independent.co.uk/ (1)
    over 2%: `no counterpart, graphics` 99 units = 2.6%, on https://www.costco.com/ (53), https://www.target.com/ (24), https://www.walmart.com/ (12), https://www.epa.gov/ (5), https://www.noaa.gov/ (4), and 1 more
  pages: 14 compared against 20: not met
  spread: first run 57.5%, second run 71.4% (2735 of 3831): 13.9 points against 2: not met
  finding: the figure moved by 13.9 points between the two runs of the same build on the same pages, more than 2
160.0.8195.19 devtools-macos:
  figure: 2269 of 4043 units = 56.1% against 90%: not met
  class: 3 classes above 2% of 4043 units; largest class `no load sweep was made of the page`, 759 units = 18.8% of the units, on https://www.ucla.edu/ (318), https://www.nsw.gov.au/ (192), https://www.ucas.com/ (141), https://www.noaa.gov/ (108); against 2%: not met
    over 2%: `no load sweep was made of the page` 759 units = 18.8%, on https://www.ucla.edu/ (318), https://www.nsw.gov.au/ (192), https://www.ucas.com/ (141), https://www.noaa.gov/ (108)
    over 2%: `page moved, links` 180 units = 4.5%, on https://www.homedepot.com/ (124), https://www.nbcnews.com/ (47), https://www.healthcare.gov/ (4), https://www.justice.gov/ (4), https://www.diffchecker.com/ (1)
    over 2%: `no counterpart, formFields` 88 units = 2.2%, on https://www.target.com/ (37), https://www.homedepot.com/ (18), https://www.sydney.edu.au/ (14), https://www.nbcnews.com/ (9), https://www.diffchecker.com/ (7), and 2 more
  pages: 16 compared against 20: not met
  spread: first run 56.1%, second run 60.4% (2307 of 3821): 4.3 points against 2: not met
  finding: the figure moved by 4.3 points between the two runs of the same build on the same pages, more than 2
159.0.8154.6 devtools-linux:
  figure: 2386 of 4243 units = 56.2% against 90%: not met
  class: 7 classes above 2% of 4243 units; largest class `no load sweep was made of the page`, 459 units = 10.8% of the units, on https://www.ucla.edu/ (318), https://www.ucas.com/ (141); against 2%: not met
    over 2%: `no load sweep was made of the page` 459 units = 10.8%, on https://www.ucla.edu/ (318), https://www.ucas.com/ (141)
    over 2%: `past the end of the predicted walk, the test finished` 153 units = 3.6%, on https://www.nsw.gov.au/ (78), https://www.ucas.com/ (42), https://www.diffchecker.com/ (32), https://jsfiddle.net/ (1)
    over 2%: `no counterpart, formFields` 143 units = 3.4%, on https://www.costco.com/ (51), https://www.target.com/ (39), https://www.nbcnews.com/ (15), https://www.sydney.edu.au/ (14), https://www.diffchecker.com/ (7), and 5 more
    over 2%: `no counterpart, links` 127 units = 3.0%, on https://www.target.com/ (43), https://www.noaa.gov/ (32), https://www.walmart.com/ (28), https://www.epa.gov/ (21), https://jsfiddle.net/ (3)
    over 2%: `page moved, stops` 114 units = 2.7%, on https://www.healthcare.gov/ (84), https://www.walmart.com/ (22), https://www.justice.gov/ (4), https://www.nsw.gov.au/ (2), https://www.diffchecker.com/ (1), and 1 more
    over 2%: `no counterpart, graphics` 113 units = 2.7%, on https://www.costco.com/ (63), https://www.target.com/ (22), https://www.walmart.com/ (13), https://www.epa.gov/ (5), https://www.noaa.gov/ (4), and 3 more
    over 2%: `page moved, links` 110 units = 2.6%, on https://www.walmart.com/ (55), https://www.nbcnews.com/ (45), https://www.healthcare.gov/ (4), https://www.justice.gov/ (4), https://www.diffchecker.com/ (1), and 1 more
  pages: 17 compared against 20: not met
  spread: first run 56.2%, second run 57.8% (2082 of 3602): 1.6 points against 2: met
159.0.8154.6 devtools-macos:
  figure: 2695 of 4189 units = 64.3% against 90%: not met
  class: 4 classes above 2% of 4189 units; largest class `no load sweep was made of the page`, 141 units = 3.4% of the units, on https://www.ucas.com/ (141); against 2%: not met
    over 2%: `no load sweep was made of the page` 141 units = 3.4%, on https://www.ucas.com/ (141)
    over 2%: `no counterpart, formFields` 122 units = 2.9%, on https://www.costco.com/ (47), https://www.target.com/ (37), https://www.sydney.edu.au/ (14), https://www.nbcnews.com/ (9), https://www.diffchecker.com/ (7), and 4 more
    over 2%: `page moved, links` 111 units = 2.6%, on https://www.walmart.com/ (55), https://www.nbcnews.com/ (47), https://www.healthcare.gov/ (4), https://www.justice.gov/ (4), https://www.diffchecker.com/ (1)
    over 2%: `no counterpart, graphics` 107 units = 2.6%, on https://www.costco.com/ (63), https://www.target.com/ (20), https://www.walmart.com/ (13), https://www.epa.gov/ (5), https://www.noaa.gov/ (4), and 2 more
  pages: 17 compared against 20: not met
  spread: first run 64.3%, second run 63.3% (2160 of 3413): 1.0 points against 2: met

90% figure bar: not met (met on 0 of 4 readings); 2% class bar: not met (met on 0 of 4); 20 pages: not met (met on 0 of 4); spread within 2 points: not met (met on 2 of 4)
```

## The figures

The first fleet capture against the first passive run, every channel. A listed figure is this column. The "second run" column is the second capture against the second run: a check, not the figure. The listed readings are Linux and macOS;
ubuntu-latest is the control and is reported, not listed.

| Playwright | Chromium | reading | agreement | pages compared | the fleet against itself (ceiling) | second run | spread |
|---|---|---|---|---|---|---|---|
| 1.66.0 | 160.0.8195.19 | DevTools, Linux | **57.5%** (2210 of 3845) | 14 of 32 | 89.3% (3435 of 3845) | 71.4% (2735 of 3831) | 13.9 points |
| 1.66.0 | 160.0.8195.19 | DevTools, macOS | **56.1%** (2269 of 4043) | 16 of 32 | 85.8% (3469 of 4043) | 60.4% (2307 of 3821) | 4.3 points |
| 1.66.0 | 160.0.8195.19 | DevTools, ubuntu-latest (control, not listed) | **63.4%** (2284 of 3605) | 14 of 32 | 92.4% (3332 of 3605) | 66.6% (2737 of 4110) | 3.2 points |
| 1.65.2 | 159.0.8154.6 | DevTools, Linux | **56.2%** (2386 of 4243) | 17 of 32 | 89.1% (3780 of 4243) | 57.8% (2082 of 3602) | 1.6 points |
| 1.65.2 | 159.0.8154.6 | DevTools, macOS | **64.3%** (2695 of 4189) | 17 of 32 | 89.1% (3731 of 4189) | 63.3% (2160 of 3413) | 1.0 points |
| 1.65.2 | 159.0.8154.6 | DevTools, ubuntu-latest (control, not listed) | **78.5%** (3237 of 4125) | 18 of 32 | 92.0% (3795 of 4125) | 61.3% (2165 of 3533) | 17.2 points |

The ceiling is lower than round two's (97%): the fleet's two captures of a page differ more on these pages (`page moved` below lists them).
`supported-versions.json` carries these six figures under `measured`; round two's six are under `earlier`, round 2, and round one's are as they were.

## The gate that moved the freeze, and the figures with and without the pages it concerns

`round.py report` refused every reading: in each, 1 to 5 compared pages had a **second passive run that recorded no unit at all** (`banner_state.require`, A11-583, "measure it again"). The remedy, measuring again, needs a new CI run, and the CI budget
for this ticket was already past its cap; the plan puts a change to the measure out of scope. The owner decided it (https://linear.app/a11ign/issue/A11-612/featmiddleware-agreement-round-3-held-out-agreement-on-30-fresh-pages, "Decisions (Owner (Claude, delegated by the chairman), 2026-12-15)"):
`round.py report` accepts a second passive reading with no unit, lists those pages, and this write-up says the freeze moved, with the figure given **with and without** those pages. The change touches only that gate
(`banner_state.require`, `banner_state.second_without_unit`, and the `secondRunUnread` entry `round.py` writes into each `rates.json`); nothing the figure reads was changed. **The freeze moved after the readings**:
`banner_state.py` and `round.py` (and their tests) differ from the commit `make_freeze.py` names, so `make_freeze.py check` fails from the commit that made the change, and passes up to the one before it (`.acceptance` says which).
The figures above are the ones `measure.py` wrote before the gate was opened: the second passive reading is not read by the figure (`measure.compared_status` reads the first), and the figure is the same with the gate as it was and with it changed
(`agreement.txt` of each reading is reproduced byte for byte from the records and the uncommitted reports).

| reading | pages with a second run that recorded nothing | the figure, as above | with those pages left out |
|---|---|---|---|
| 160 Linux | target.com, walmart.com | 57.5% (2210 of 3845) | 62.4% (1991 of 3189) |
| 160 macOS | homedepot.com | 56.1% (2269 of 4043) | 60.0% (2166 of 3608) |
| 160 ubuntu | techcrunch.com (another page state: no units in the figure) | 63.4% (2284 of 3605) | 63.4% (2284 of 3605) |
| 159 Linux | census.gov | 56.2% (2386 of 4243) | 54.1% (2127 of 3935) |
| 159 macOS | census.gov, costco.com, diffchecker.com, nbcnews.com, ucla.edu | 64.3% (2695 of 4189) | 67.3% (1947 of 2894) |
| 159 ubuntu | news.ycombinator.com, slashdot.org, nbcnews.com, zappos.com | 78.5% (3237 of 4125) | 76.3% (2365 of 3100) |

**It makes no difference to the verdict, and some to the number**: leaving these pages out moves a listed figure by -2.1 to +4.9 points, and no listed reading comes within 22 points of 90% either way. The gate change itself moves no figure.

## Read this before using a figure

**The largest thing in this round is that the runtime records nothing at all for a third of the page-runs.** In each run, 7 to 15 of the 32 pages have a walk with no predicted speech whatever (124 of the 384 page-runs, 22 pages; `cornell.edu` in 12 of 12 runs;
`homedepot.com`, `marksandspencer.com`, `zappos.com` in 10 of 12). Such a page has no reading, so it is **not compared** (`nothing predicted` below): that, and not the pages' own behaviour, is why **only 14 to 17 of 32 pages compare**.
It is the same on the agents host and on both runners, so it is the middleware's and not a host's. Each Linux run's `run.json` says `the runtime exited 1`; one run's runtime log held `TypeError: '<' not supported between instances of 'str' and 'int'`
in `predict.py`'s `on_page_event` (not kept: the log was overwritten by the next run). Which page is silent changes from run to run (3 to 13 pages are silent in one run of a reading and not in the other), and this is the largest reason the figures swing.
It is written as a ticket below, for round 4, and nothing was done about it here: the pages are held out.

* **A11-611's promise is not kept.** Every run has 8 to 16 pages with no `load` sweep, and **no `sweep-skipped` record in any run** (`sweepsNotMade` is empty on all 384 page-runs). Most of those are the silent pages; 2 to 5 a run (`ucla.edu`, `ucas.com`, `nsw.gov.au`, `noaa.gov`) have speech and no sweep,
  and every unit of their lists is a miss: that is the largest class (1818 units, 26.9% of the misses).
* **A few pages move a figure.** Leaving out the 1 to 5 pages in the table above moves a listed figure by -2.1 to +4.9 points.
* **The two bars that need pages and runs are not met**: 14 to 17 pages compared against 20, a spread above 2 points on 160 Linux and macOS.

## The pages

32 pages selected from 120 candidates (6 per category by the DOM rule of `rule.md`, 30 in all, and 2 more for the `tables` coverage rule, `census.gov` and `worldtimebuddy.com`; `long lists` has 2 pages and is short, as `held-out-pages.json` records), none on a host of round one or two.
`craigslist.org` and `stackoverflow.com/questions` could not be captured by the fleet (the first was another address after 30 s, the second answered HTTP 403, in both jobs): they leave the figure and are counted.
Nothing was replaced after the freeze.

| category | page | 160 Linux | 160 macOS | 159 Linux | 159 macOS |
|---|---|---|---|---|---|
| gov | epa.gov | compared | compared | compared | compared |
| gov | healthcare.gov | compared | compared | compared | compared |
| gov | justice.gov | compared | compared | compared | compared |
| gov | nsw.gov.au | compared | compared | compared | compared |
| gov | noaa.gov | compared | compared | compared | compared |
| gov | archives.gov | compared | compared | compared | compared |
| education | edx.org | banner state differs | banner state differs | banner state differs | banner state differs |
| education | ucla.edu | compared | compared | compared | compared |
| education | sydney.edu.au | compared | compared | compared | compared |
| education | ucas.com | compared | compared | compared | compared |
| education | kcl.ac.uk | banner state differs | banner state differs | banner state differs | banner state differs |
| education | cornell.edu | nothing predicted | nothing predicted | nothing predicted | nothing predicted |
| commerce | costco.com | compared | nothing predicted | compared | compared |
| commerce | homedepot.com | nothing predicted | compared | nothing predicted | nothing predicted |
| commerce | marksandspencer.com | nothing predicted | nothing predicted | nothing predicted | nothing predicted |
| commerce | target.com | compared | compared | compared | compared |
| commerce | zappos.com | nothing predicted | nothing predicted | nothing predicted | nothing predicted |
| commerce | walmart.com | compared | nothing predicted | compared | compared |
| news | news.ycombinator.com | nothing predicted | nothing predicted | nothing predicted | nothing predicted |
| news | nbcnews.com | nothing predicted | compared | compared | compared |
| news | independent.co.uk | compared | nothing predicted | nothing predicted | nothing predicted |
| news | slashdot.org | nothing predicted | nothing predicted | compared | nothing predicted |
| news | techcrunch.com | banner state differs | nothing predicted | nothing predicted | nothing predicted |
| news | vox.com | nothing predicted | not the same page | not the same page | not the same page |
| app-like | craigslist.org | no fleet capture | no fleet capture | no fleet capture | no fleet capture |
| app-like | diffchecker.com | nothing predicted | compared | compared | compared |
| app-like | stackoverflow.com/questions | no fleet capture | no fleet capture | no fleet capture | no fleet capture |
| app-like | calculator.net | nothing predicted | compared | nothing predicted | compared |
| app-like | jsfiddle.net | nothing predicted | not the same page | compared | not the same page |
| app-like | tablesgenerator.com | compared | compared | nothing predicted | compared |
| gov | census.gov | nothing predicted | compared | compared | compared |
| app-like | worldtimebuddy.com | banner state differs | nothing predicted | nothing predicted | nothing predicted |

The ubuntu-latest control compares 14 (160) and 18 (159). `not the same page` is a page whose fleet capture differs from the passive browser's in its title or counts; `banner state differs` is a banner open on one side only (`page state`), below.

## The cookie banner and the page's state

`banner-states.json` holds every fleet record's and passive run's state (448 readings). A page is compared only when the banner is open on both sides or on neither (A11-583).
* `edx.org` and `kcl.ac.uk`: the fleet's captures record `dismissed` (no consent choice among their units) where every passive run saw a banner open: not compared, on every reading. `techcrunch.com` and `worldtimebuddy.com` differ in some readings.
* 129 of 448 readings record **no state** because the reading has no unit (the silent walks above); none of them is on a compared page's first reading (that is refused), and the second-run ones are the ones this round's gate change lists.
* Capture protocol 24 records no `leftOpen`, as in round two: no page's stops were set aside for disclosures left open.
* `round.py`'s "not in the figure" line counts the units of the other-page-state pages: 427 to 502 units per reading.
* **A11-614** (a page behind a modal from its first read; its fix, pull request 78, merged on `main` after the freeze and is **not in these readings**) cannot be told from the silent walks: no sweep carries `dialogOnly` or `nearlyEmpty` in any run, so this round shows **0** units for it, which is not a statement that it did not happen.
* The measure's out-of-figure units: `outside-page` 29 to 43 and `second-lap` 21 to 27 per listed reading (`sydney.edu.au`, `ucas.com`, `calculator.net`: the fleet's Tab walk left the page; `epa.gov`, `noaa.gov`, `archives.gov`: it went round again); `not-reached` 0.

## Rate per shape, and the low-confidence shapes

The ten commonest shapes of 160 Linux (`rates.json` in each figure folder has every shape, with its misses by cause). `LOW` is a low-confidence shape: the upper end of its 95% Wilson interval is below the reading's overall rate and some of its misses are the middleware's.

| shape | 160 Linux | 160 macOS | 159 Linux | 159 macOS | fleet against itself (160 Linux) |
|---|---|---|---|---|---|
| NAME + ROLE | 61.6% (485/787) | 53.8% (486/904) | 65.1% (587/901) | 75.9% (676/891) | 96.3% |
| NAME + ROLE + STATE + STATE | 75.1% (410/546) | 83.9% (574/684) | 70.7% (456/645) | 78.0% (533/683) | 96.9% |
| NAME + ROLE + ROLE | 47.4% (81/171) LOW | 48.9% (66/135) | 30.1% (40/133) LOW | 27.1% (32/118) LOW | 95.9% |
| NAME + ROLE + LEVEL + ROLE | 91.4% (149/163) | 32.2% (19/59) LOW | 76.5% (26/34) | 64.7% (22/34) | 95.1% |
| NAME + ROLE + STATE | 67.1% (106/158) | 64.2% (147/229) | 62.1% (121/195) | 71.9% (143/199) | 86.7% |
| ROLE + COUNT + NAME + ROLE | 60.6% (83/137) | 47.0% (71/151) LOW | 62.4% (93/149) | 82.0% (123/150) | 97.8% |
| NAME + ROLE + STATE + STATE + STATE | 18.8% (25/133) LOW | 50.0% (30/60) | 47.5% (28/59) | 50.0% (30/60) LOW | 97.0% |
| NAME + ROLE + LEVEL | 53.0% (53/100) | 41.1% (60/146) LOW | 49.0% (76/155) | 53.5% (84/157) LOW | 89.0% |
| NAME + ROLE + NAME | 52.2% (35/67) | 87.2% (34/39) | 46.7% (28/60) | 54.2% (39/72) | 95.5% |
| NAME + ROLE + ROLE + LEVEL | 74.6% (50/67) | 51.3% (60/117) | 84.4% (119/141) | 82.9% (97/117) | 98.5% |

Low-confidence shapes: 160 Linux 31 of 329, 160 macOS 29 of 343, 159 Linux 36 of 396, 159 macOS 31 of 369.

## The top miss causes, by count

The four listed readings, first runs: **6760 misses** in the figure (1252 more are `page state`, outside it). `python3 agreement/round2_records.py causes results/agreement-round-3` prints this, with its examples, from the committed files; **no page's speech is quoted here**, because the repository is public.
Every miss has its one cause from the rule's closed list (`misses.json`, `round.txt`); the table groups the misses by what a fix starts from: first whether the page had a sweep and a finished walk, then cause and channel.
The eight groups below are every class above 2% of a listed reading's units (`bars`), and the top eight by count.

| # | group | misses | share | 160 Linux | 160 macOS | 159 Linux | 159 macOS |
|---|---|---|---|---|---|---|---|
| 1 | no load sweep was made of the page | 1818 | 26.9% | 459 | 759 | 459 | 141 |
| 2 | no counterpart, form fields | 474 | 7.0% | 121 | 88 | 143 | 122 |
| 3 | page moved between the fleet captures, links | 470 | 7.0% | 69 | 180 | 110 | 111 |
| 4 | past the predicted walk, the test finished | 417 | 6.2% | 130 | 63 | 153 | 71 |
| 5 | no counterpart, links | 394 | 5.8% | 133 | 54 | 127 | 80 |
| 6 | no counterpart, graphics | 372 | 5.5% | 99 | 53 | 113 | 107 |
| 7 | page moved between the fleet captures, Tab stops | 345 | 5.1% | 113 | 50 | 114 | 68 |
| 8 | unexplained, Tab stops | 325 | 4.8% | 125 | 67 | 84 | 49 |

Ready to file (the plan's wording: the owner files them), with each group's pages and counts, and a start file:

1. **`fix(middleware): a page's load sweep is not made and no sweep-skipped record says so, ucla.edu, ucas.com, nsw.gov.au, noaa.gov, 1818 units`**
   Pages: ucla.edu 954, ucas.com 564, nsw.gov.au 192, noaa.gov 108. Zero `sweep-skipped` records in 12 runs (A11-611 expected one per skipped sweep). Start: `middleware/runtime/predict.py` (`schedule_sweep`, `run_sweep`, the `sweep-skipped` record).
2. **`fix(middleware): form fields NVDA's sweep lists are missing from the prediction, costco.com, target.com, sydney.edu.au, nbcnews.com, diffchecker.com, homedepot.com, 474 units`**
   Pages: costco.com 152, target.com 152, sydney.edu.au 56, nbcnews.com 33, diffchecker.com 21, homedepot.com 18. Settle which side is wrong first (A11-609: the fleet's probe opened controls on pages like these). Start: `q3/sweep.py`, `middleware/runtime/axtree.py`.
3. **`fix(middleware): links that differ between the fleet's two captures are scored as misses, walmart.com, nbcnews.com, homedepot.com, healthcare.gov, justice.gov, 470 units`**
   Pages: walmart.com 164, nbcnews.com 139, homedepot.com 124, healthcare.gov 16, justice.gov 16, independent.co.uk 7. The two captures of these pages disagree with each other (the ceiling shows it), so this is the fleet's page state and A11-609's attribution
   (probe-opened controls, content that rotates or grows on scroll), not the prediction. Start: `middleware/agreement/measure.py` (`page moved`), the capture's scroll growth.
4. **`fix(middleware): the predicted Tab walk ends before the fleet's although the test finished, nsw.gov.au, diffchecker.com, ucas.com, 417 units`**
   Pages: nsw.gov.au 228, diffchecker.com 95, ucas.com 84, walmart.com 9, jsfiddle.net 1. Start: `middleware/runtime/predict.py` (the walk), `middleware/sample-suite/tests/corpus/corpus.spec.ts` (180 s).
5. **`fix(middleware): links NVDA's sweep lists are missing from the prediction, target.com, walmart.com, epa.gov, noaa.gov, 394 units`**
   Pages: target.com 152, walmart.com 90, epa.gov 84, noaa.gov 64, jsfiddle.net 3, independent.co.uk 1. Same start and same caveat as 2.
6. **`fix(middleware): graphics NVDA's sweep lists are missing from the prediction, costco.com, target.com, walmart.com, homedepot.com, epa.gov, noaa.gov, 372 units`**
   Pages: costco.com 179, target.com 88, walmart.com 38, homedepot.com 24, epa.gov 20, noaa.gov 12. Same start and caveat as 2 (A11-602 is the same question for graphics, links, lists and frames).
7. **`fix(middleware): Tab stops that differ between the fleet's two captures are scored as misses, healthcare.gov, walmart.com, homedepot.com, justice.gov, 345 units`**
   Pages: healthcare.gov 218, walmart.com 66, homedepot.com 32, justice.gov 16, nsw.gov.au 8, diffchecker.com 3. Same attribution as 3.
8. **`fix(middleware): predicted Tab stops stand where NVDA speaks something else, independent.co.uk, ucas.com, census.gov, walmart.com, diffchecker.com, healthcare.gov, 325 units`**
   Pages: independent.co.uk 86, ucas.com 56, census.gov 55, walmart.com 28, diffchecker.com 20, healthcare.gov 18. These are the causes A11-607 left open (`middleware/agreement/tab_stop_causes.py`: unresolved focus moves, state words such as expanded/collapsed, the first words differing). Start: `middleware/runtime/predict.py`, `emu/`.
9. **For round 4, as its own item: `fix(middleware): a walk records no speech at all for a page, cornell.edu, homedepot.com, marksandspencer.com, zappos.com, news.ycombinator.com, independent.co.uk, techcrunch.com, 124 of 384 page-runs on 22 pages`**
   Not a miss: the page is not compared, so it is **absent from the 6760**. 7 to 15 of 32 pages per run, on all three hosts; which pages differs between the two runs of a reading (2 to 13 pages in one run and not the other). The runtime's `run.json` says `the runtime exited 1` in every Linux run; a
   `TypeError` in `predict.py`'s `on_page_event` (an event's time a string where an integer is sorted) was seen once, in a log that was not kept. Start: `middleware/runtime/main.py` (`handle`), `middleware/runtime/predict.py` (`on_page_event`), then `run.json`'s `lostEvents` and `failure`.
10. **The spread finding, for round 4: `fix(middleware): the same page is predicted in one run and silent in the next, 160 Linux 13.9 points and 160 macOS 4.3 between two runs of one build, 7 and 3 pages`**
    Item 9 is the likely reason: 7 pages (160 Linux) and 3 (160 macOS) are silent in one run and not in the other. It does not explain every spread by count (159 macOS has 13 such pages and a spread of 1.0 point), so which pages differ matters, and that was not worked out. The control moves too: 160 ubuntu 3.2 and 159 ubuntu 17.2 points.
11. `fix(middleware): Tab stops of the macOS reading with cause macos: node, healthcare.gov, census.gov, nsw.gov.au, 113 units` (below the 2% bar, macOS only): healthcare.gov 53, census.gov 44, nsw.gov.au 11, target.com 5. Start: `middleware/runtime/devtools.py`.

**A11-607, A11-609, A11-614, as the plan asks.** Group 8 and the Tab-stop part of 7 are A11-607's open causes. Groups 2, 3, 5 to 7 are largely fleet-side page state (A11-609), and the `page moved` groups are the measure noticing it. A11-614 shows as 0 units (no `dialogOnly` or `nearlyEmpty` sweep).
The `page state` units (1252, outside the figure) are separate from all of these.

## Lost events, sweeps and time limits, per run

Recorded, not acted on: no run was dropped or repeated for them (`passive-runs.json`). The `late`, `nearlyEmpty`, `dialogOnly` and `sweep-skipped` counts and the silent walks are read from each run's report, which is not committed.

| reading | run | lost events (no node / ignored) | pages with no load sweep | of them, walk recorded no speech | empty load sweeps | load sweeps made | `late` | `nearlyEmpty` / `dialogOnly` | `sweep-skipped` | tests that did not pass |
|---|---|---|---|---|---|---|---|---|---|---|
| 160 Linux | 1 / 2 | 4 (4/0) / 28 (28/0) | 14 / 12 | 12 / 11 | 0 / 1 | 28 / 30 | 2 / 0 | 0 / 0 | 0 / 0 | 7 / 7 |
| 160 macOS | 1 / 2 | 23 (3/20) / 31 (12/19) | 16 / 13 | 10 / 9 | 1 / 1 | 20 / 24 | 0 / 0 | 0 / 0 | 0 / 0 | 6 / 6 |
| 160 ubuntu | 1 / 2 | 3 (2/1) / 25 (7/18) | 16 / 8 | 15 / 7 | 0 / 0 | 20 / 31 | 0 / 1 | 0 / 0 | 0 / 0 | 6 / 7 |
| 159 Linux | 1 / 2 | 20 (17/3) / 10 (10/0) | 14 / 14 | 12 / 12 | 0 / 0 | 23 / 24 | 0 / 0 | 0 / 0 | 0 / 0 | 7 / 7 |
| 159 macOS | 1 / 2 | 72 (51/21) / 2 (2/0) | 10 / 16 | 9 / 12 | 0 / 0 | 29 / 23 | 1 / 0 | 0 / 0 | 0 / 0 | 6 / 6 |
| 159 ubuntu | 1 / 2 | 17 (8/9) / 23 (12/11) | 9 / 9 | 7 / 8 | 0 / 1 | 29 / 33 | 0 / 0 | 0 / 0 | 0 / 0 | 7 / 7 |

`late` re-sweeps: 4 in all 12 runs. `nearlyEmpty` and `dialogOnly`: **0**, and `sweep-skipped`: **0**, in all 12 runs. A reader should not read the zeros as "fixed": the pages that would show them are the silent ones.
6 or 7 of the 32 tests do not pass in each run; a test that does not pass still attaches what was predicted up to that point.

## Round two, for the record

Round two (`../agreement-round-2/`, 2026-12-14, 25 pages, 17 to 19 compared) read 55.3% to 62.8% on its four listed readings before A11-606 to A11-611. Round three's pages are new, its population larger, and 14 to 17 pages compared against its 17 to 19: the figures are **not
comparable one to one** and no "up" or "down" is claimed. Its six figures stay in `supported-versions.json` under `earlier`. Round one's (`../agreement-round-1/`) are unchanged. Round two's pages and round three's are seen from here on; the next held-out figure is round 4.

## The records, and scoring them again

`fleet-records.tar.gz` holds the 64 fleet records (`fleet-records.sha256` the manifest); `fleet-job.json` the two jobs; `fleet-readings.json` each capture's date and environment; `passive-runs.json` the 12 runs; `banner-states.json` the state of every reading; `bars.txt` the bars above;
`round.txt`, `round.json` and `held-out/<build>/<reading>/` (`agreement.txt`, `agreement-second.txt`, `misses.json`, `rates.json`). The six `agreement.txt` were reproduced byte for byte from the records and the uncommitted reports before they were pushed.
The CI run `agreement-round-3.yml` (run 49544956149, both jobs succeeded; ubuntu 50 minutes, macOS 52 at 10×: **570 weighted minutes**) holds the macOS and ubuntu-latest reports, which expire and are not committed; the Linux reports are on the agents host.

## What this does and does not say

* The figures are what the middleware predicted, advisory, never evidence (ADR 0047). They are not an accuracy of NVDA, nor of Chromium, and they are below the owner's production bar on every listed reading.
* The pages were chosen from the DOM alone, before any capture, and are held out until this write-up: they are seen now.
* The comparison of Chromium 160 against 159 says nothing on these numbers: the spread between two runs of one build is larger than the difference between the builds.
* `bars.txt` is the verdict. Where a figure and this prose differ, `bars.txt` and `rates.json` are right.
