# Round two of the agreement (A11-584): the baseline

Foresay's predicted speech against the fleet's NVDA, per unit, on **25 held-out pages**, measured 2026-12-14 (captures 23:34Z to 00:20Z, passive runs 23:31Z to 01:01Z) with Playwright 1.66.0 (Chromium `160.0.8195.19`)
and 1.65.2 (`159.0.8154.6`) against Edge 156.0.4314.42 and NVDA 2026.1.1 (`boxes.md`). The method is `rule.md`, frozen before the first capture (`freeze.json`, commit `940b32ea73`, 2026-12-14T23:29:27Z).
Everything here is a **measured** prediction: advisory, never evidence (ADR 0047). There is **no target and no gate** (A11-228). This is the baseline later accuracy rounds are judged against; no "up" or
"down" against round one is claimed.

## The figures

The first fleet capture against the first passive run, every channel. A listed figure is this column. The "second" column is the second capture against the second run: a check, not the figure.

| Playwright | Chromium | reading | agreement | pages compared | the fleet against itself (ceiling) | second run |
|---|---|---|---|---|---|---|
| 1.66.0 | 160.0.8195.19 | DevTools, Linux | **62.4%** (2493 of 3992) | 19 of 25 | 97.2% (3879 of 3992) | 62.0% (2791 of 4501, 20 pages) |
| 1.66.0 | 160.0.8195.19 | DevTools, macOS | **62.8%** (2214 of 3525) | 17 of 25 | 97.1% (3424 of 3525) | 54.8% (1940 of 3543) |
| 1.66.0 | 160.0.8195.19 | DevTools, ubuntu-latest (control, not listed) | **64.1%** (2261 of 3525) | 17 of 25 | 97.1% (3424 of 3525) | 63.9% (2265 of 3543) |
| 1.65.1, 1.65.2 | 159.0.8154.6 | DevTools, Linux | **55.9%** (2230 of 3992) | 19 of 25 | 97.2% (3879 of 3992) | 67.3% (2699 of 4010) |
| 1.65.1, 1.65.2 | 159.0.8154.6 | DevTools, macOS | **55.3%** (1951 of 3525) | 17 of 25 | 97.1% (3424 of 3525) | 57.4% (2035 of 3543) |
| 1.65.1, 1.65.2 | 159.0.8154.6 | DevTools, ubuntu-latest (control, not listed) | **63.6%** (2242 of 3525) | 17 of 25 | 97.1% (3424 of 3525) | 58.8% (2238 of 3808, 18 pages) |

## Read this before using a figure

**The figures swing between two runs of the same build on the same pages, and the largest reason is in the runtime.** Two things leave whole pages without swept units (headings, landmarks, form fields, graphics,
links, lists, frames), so those units are all misses:

* **A runtime sweeps at most 12 page states** (`SWEEP_LIMIT`, `middleware/runtime/predict.py`), and each Playwright worker has one runtime, so this suite's two workers sweep 24 between them. In 25 pages, 4 to 7 pages
  a run get no `load` sweep, and *which* pages depends on the order the tests happen to run in. Only `skippedSweeps` in `run.json` says so: the page's report does not.
* **A page's `load` sweep can come back empty**, mostly on macOS (up to 6 pages a run; at most 2 on the other two hosts). Why is not established.

These two hold **3197 of the 6146 misses (52%)** of the four listed readings. They are the runtime as a user has it today, so the figure includes them and the rule is unchanged. But it means:

* a difference of several points between two builds or hosts here says nothing about the builds or hosts;
* **one page still moves a figure by 3 to 4 points** (leaving out `timeanddate.com` moves it by between -4.1 and +4.4, over the six readings). The ticket's aim of a population large enough that one page no longer does is
  **not met**;
* **fewer than 20 pages were compared** (17 to 19 of 25, below).

## The pages

`candidates.json` (72 addresses: 60 committed before any was opened, 12 more added after the first selection and before the emulator or the fleet had read any page) and `held-out-pages.json` (the 25 taken, each with its category, features and reason, and every other candidate with why not: 38 had fewer than ten tab
stops or no text field, 7 were over the quota, 2 would not open). No host is one the emulator was fitted or fixed on.

| category | page | compared (first runs) |
|---|---|---|
| gov | irs.gov/forms-instructions-and-publications | all six |
| gov | fda.gov/safety/recalls-market-withdrawals-safety-alerts | Linux only: the runners got a page titled "document" with no headings or links |
| gov | nps.gov/findapark/index.htm | all six |
| gov | canada.ca/en/services/taxes.html | all six |
| gov | catalog.data.gov/dataset | all six |
| education | classes.berkeley.edu/search/class | none: the fleet was redirected (`boxes.md`) |
| education | ed.ac.uk/studying/undergraduate/degrees | none: the fleet was redirected |
| education | ocw.mit.edu/search/ | all six |
| education | tcd.ie/courses/ | all six |
| education | gutenberg.org/ebooks/ | all six |
| commerce | booking.com | none: banner state differs, or (159 Linux and macOS) not the same page |
| commerce | amtrak.com/home.html | all six |
| commerce | ryanair.com/gb/en | all six |
| commerce | nationwide.co.uk/savings/ | all six |
| commerce | abebooks.co.uk | all six |
| news | euronews.com | all six |
| news | abc.net.au/news | none: the fleet was redirected |
| news | voanews.com | all six |
| news | pbs.org/newshour/ | none: banner state differs |
| news | aljazeera.com | none: banner state differs |
| app-like | timeanddate.com/worldclock/ | all six |
| app-like | regex101.com | all six |
| app-like | caniuse.com | all six |
| app-like | crates.io/search?q=parser | all six |
| app-like | xe.com/currencyconverter/ | Linux only: banner state differs on the runners |

## The cookie banner and the page's state

`banner-states.json` holds every fleet record's and passive run's state. A page is compared only when the banner is open on both sides or on neither (A11-583). Nobody pressed anything on either side.

* `pbs.org`, `aljazeera.com`, `xe.com` (runners): the passive browser's reading has the banner's buttons, the fleet's has none. The fleet's `dismissed` there means the rule found no consent choice among its units on a page
  that shows a banner elsewhere; it does not mean someone dismissed it.
* `booking.com`: the other way round (open for the fleet, not found in the passive reading).
* The cross-check (`consent` in `held-out-pages.json`, read from the DOM) says a notice is visible on `ryanair.com`, where every reading records `none`, and on `xe.com`, where the Linux runs do. A banner wording
  `banner_state.py` does not tell would look like this; it was not changed against these pages.
* **No record carries `leftOpen`** (capture protocol 24), so no page's Tab stops were set aside for disclosures left open, and the combo-box count A11-595 asked for could not be made. The fleet's probe did open
  controls on some pages (`Level` and `Topics` on `ocw.mit.edu`, the filters on `catalog.data.gov`); what they showed is in the figure. How many misses that accounts for was not counted.

`round.py`'s "not in the figure" line counts the units of these pages: 660 to 1528 per reading.

## Rate per shape, and the low-confidence shapes

The ten commonest shapes (`rates.json` in each figure folder has every shape, with its misses by cause; `round.txt` has the tables by channel). `LOW` is a low-confidence shape: the upper end of its 95% Wilson interval
is below the reading's overall rate and some of its misses are the middleware's.

| shape | 160 Linux | 160 macOS | 159 Linux | 159 macOS | fleet against itself (160 Linux) |
|---|---|---|---|---|---|
| NAME + ROLE + STATE + STATE | 78.2% (613/784) | 81.5% (568/697) | 76.9% (603/784) | 81.3% (567/697) | 96.4% |
| NAME + ROLE | 63.7% (484/760) | 56.0% (350/625) LOW | 55.8% (424/760) | 53.4% (334/625) | 99.7% |
| NAME + ROLE + STATE | 46.1% (135/293) LOW | 37.4% (99/265) LOW | 45.1% (132/293) LOW | 35.5% (94/265) LOW | 98.0% |
| NAME + NAME + NAME + ROLE | 3.5% (5/141) LOW | 97.9% (138/141) | 2.8% (4/141) LOW | 2.8% (4/141) LOW | 100.0% |
| ROLE + COUNT + NAME + ROLE | 69.4% (93/134) | 53.2% (59/111) LOW | 56.0% (75/134) | 48.6% (54/111) | 100.0% |
| NAME + ROLE + STATE + STATE + STATE | 63.5% (61/96) | 60.8% (48/79) | 61.5% (59/96) | 59.5% (47/79) | 99.0% |
| NAME | 55.3% (47/85) | 67.6% (46/68) | 54.1% (46/85) | 64.7% (44/68) | 89.4% |
| NAME + ROLE + LEVEL | 63.5% (54/85) | 34.7% (25/72) LOW | 48.2% (41/85) | 29.2% (21/72) LOW | 98.8% |
| NAME + ROLE + STATE + STATE + NAME | 53.2% (42/79) | 74.3% (55/74) | 65.8% (52/79) | 71.6% (53/74) | 92.4% |
| NAME + NAME + NAME + NAME + ROLE | 6.9% (5/72) LOW | 98.6% (71/72) | 6.9% (5/72) LOW | 6.9% (5/72) LOW | 100.0% |

Low-confidence shapes: 160 Linux 24 of 326, 160 macOS 30 of 300, 160 ubuntu 23 of 300, 159 Linux 23 of 326, 159 macOS 25 of 300, 159 ubuntu 21 of 300.

## The top miss causes, by count

The four listed readings, first runs: **6146 misses** in the figure (3468 more are `page state`, outside it). `python3 agreement/round2_records.py causes results/agreement-round-2` prints this from the committed files.

Every miss still has its one cause from the rule's closed list (`misses.json`, `round.txt`). Those causes are mostly `no counterpart` this round, because the ones that need an extension reading cannot be assigned
without one. So the table **groups** the misses by what a fix would start from: first whether the page had a sweep and a finished walk, then cause and channel.

| # | group | misses | share | 160 Linux | 160 macOS | 159 Linux | 159 macOS |
|---|---|---|---|---|---|---|---|
| 1 | no load sweep was made of the page | 2563 | 41.7% | 671 | 345 | 940 | 607 |
| 2 | the load sweep of the page is empty | 634 | 10.3% | 0 | 317 | 0 | 317 |
| 3 | no counterpart, form fields | 626 | 10.2% | 168 | 143 | 168 | 147 |
| 4 | no counterpart, links | 375 | 6.1% | 120 | 71 | 113 | 71 |
| 5 | unexplained, Tab stops | 317 | 5.2% | 104 | 51 | 114 | 48 |
| 6 | no counterpart, Tab stops | 304 | 4.9% | 113 | 43 | 103 | 45 |
| 7 | past the predicted walk, the test finished | 246 | 4.0% | 62 | 61 | 62 | 61 |
| 8 | past the predicted walk, the test did not finish | 212 | 3.4% | 53 | 53 | 53 | 53 |
| 9 | page moved between the fleet captures, Tab stops | 191 | 3.1% | 51 | 44 | 52 | 44 |

**The three largest are 1, 2 and 3.** Each is written below as a ticket title, ready to file.

1. **`fix(middleware): a runtime sweeps at most 12 page states, so a worker's later pages are predicted from the Tab walk alone, timeanddate, regex101, crates.io, xe, caniuse, voanews, 2563 units`**
   Pages: timeanddate.com 786, regex101.com 476, crates.io 456, xe.com 352, caniuse.com 336, voanews.com 157. Examples: timeanddate's heading `content info landmark, Follow Us, heading, level 4` and crates.io's
   `Social, heading, level 2` have nothing predicted. Start: `middleware/runtime/predict.py` (`SWEEP_LIMIT`, `schedule_sweep`), and say in the page's report when its sweep was skipped.
2. **`fix(middleware): the load sweep of a page can come back empty on macOS, nationwide, amtrak, ryanair, 634 units`**
   Pages: nationwide.co.uk 364, amtrak.com 258, ryanair.com 12. Examples: amtrak's `content info landmark, social media icons, heading, level 4`; ryanair's `We value your privacy, heading, level 2`.
   In the passive reports (not committed), the empty sweep's census counts one link on amtrak and nationwide, while the dialog sweep of the same page counts dozens. Start: `middleware/runtime/predict.py` (`run_sweep`),
   `q3/sweep.py`.
3. **`fix(middleware): form fields NVDA's sweep lists are missing from the prediction, ocw.mit.edu, catalog.data.gov, 626 units`**
   Pages: ocw.mit.edu 330 (the fleet lists 134 form fields, the prediction 51), catalog.data.gov 228 (70 and 13), nps, nationwide, canada.ca, irs. Examples: `Undergraduate, check box, not checked` (ocw);
   `Hide filters, button, expanded` (catalog, where the prediction has `Show filters ... collapsed`). The fleet's probe had opened controls on both pages, so **settle which side is wrong first** (A11-602 is the
   same question for graphics, links, lists and frames). Start: `q3/sweep.py`, `middleware/runtime/predict.py`, `middleware/runtime/axtree.py`.
4. `fix(middleware): links NVDA's sweep lists are missing from the prediction, ocw.mit.edu, nps, nationwide, irs, 375 units`
   Pages: ocw.mit.edu 144, nps.gov 116, nationwide.co.uk 82, irs.gov 25. Examples: `Research Seminar on Urban Information Systems, link` (ocw); `Back to Top, visited, same page, link` (fda). Same start and same caveat as 3.
5. `fix(middleware): predicted Tab stops stand where NVDA speaks something else, xe, voanews, caniuse, nps, euronews, gutenberg, 317 units`
   Pages: xe 48, voanews 46, caniuse 33, nps 32, euronews 28, gutenberg 21, others. In 173 the first words (usually the name) differ, often another control altogether; in 111 only state or position words do
   (expanded, collapsed, same page, visited, linked, off screen, N of M); 33 are other. Examples: NVDA `our 479 partners, button, focused`, predicted `Go to main content, link` (euronews); NVDA
   `Show per page, combo box, 25, focused, collapsed`, predicted with `1 of 4` added (irs). Start: `middleware/runtime/predict.py`, `emu/`.
6. `fix(middleware): Tab stops NVDA speaks have no counterpart in the predicted walk, nps, regex101, xe, caniuse, voanews, fda, 304 units`
   Pages: nps 92, regex101 48, xe 40, caniuse 23, voanews 20, fda 18, others. Examples: `Compare browsers, link, focused, linked` (caniuse); `Swap currencies, button, focused` (xe). Start: `middleware/runtime/predict.py`.
7. `fix(middleware): the agreement measure scores the second lap of the fleet's Tab walk as misses, crates.io, gutenberg, 246 units`
   Pages: crates.io 244 (the fleet's walk goes round again up to its 150-stop limit; the corpus test stops after one lap), gutenberg 2. Examples: `Change color scheme. Current: system, button, focused, collapsed`
   (crates.io); `Donate via Pay Pal, button, focused` (gutenberg). This is the measure, not the prediction. Start: `middleware/agreement/measure.py`, `middleware/sample-suite/tests/corpus/corpus.spec.ts`.
8. `fix(middleware): a page the corpus test cannot finish in its time limit scores every Tab stop it never reached as a miss, nps, 212 units`
   Examples: `Find national parks near me, list item, focused, 1 of 4` and the stops after it. Start: `middleware/sample-suite/base.config.ts` (180 s).
9. `fix(middleware): the agreement measure scores the browser's own toolbar as misses when the fleet's Tab walk leaves the page, crates.io, gutenberg, 148 units`
   148 of the 191 stops in group 9 are Edge's toolbar and tab strip, 37 in each listed reading: `New Tab, button, focused, New tab (Ctrl plus T)...`, `Back, button, focused, Press to go back...`. The first fleet
   capture of those two pages tabbed out of the page and the second did not, so they read `page moved`. They are in the figures above, as misses (about 0.6 points of each). Start: `middleware/agreement/measure.py`.
   The other 43 are content that changed between the two captures.

## Lost events, sweeps and time limits, per run

Recorded, not acted on: no run was dropped or repeated for them (`passive-runs.json`).

| reading | run | lost events (no node / no tree) | pages with no load sweep | pages with an empty load sweep | tests that did not pass |
|---|---|---|---|---|---|
| 160 Linux | 1 / 2 | 171 (116/55) / 175 (168/7) | 5 / 5 | 1 / 0 | 10 / 9 |
| 160 macOS | 1 / 2 | 153 (42/111) / 54 (54/0) | 6 / 7 | 6 / 5 | 9 / 9 |
| 160 ubuntu | 1 / 2 | 82 (82/0) / 103 (103/0) | 6 / 6 | 1 / 2 | 9 / 9 |
| 159 Linux | 1 / 2 | 125 (100/25) / 210 (182/28) | 6 / 4 | 1 / 1 | 9 / 9 |
| 159 macOS | 1 / 2 | 34 (34/0) / 266 (46/220) | 7 / 7 | 5 / 5 | 9 / 9 |
| 159 ubuntu | 1 / 2 | 113 (113/0) / 96 (96/0) | 6 / 6 | 1 / 1 | 9 / 9 |

By page, both runs of each reading added together (`passive-runs.json` has each run apart):

| page | 160 Linux | 160 macOS | 160 ubuntu | 159 Linux | 159 macOS | 159 ubuntu | all |
|---|---|---|---|---|---|---|---|
| pbs.org/newshour | 17 | 119 | 17 | 17 | 223 | 14 | 407 |
| abc.net.au/news | 68 | 23 | 63 | 67 | 11 | 73 | 305 |
| aljazeera.com | 68 |  |  | 69 |  |  | 137 |
| voanews.com | 32 | 3 | 35 | 13 | 12 | 38 | 133 |
| classes.berkeley.edu/search/class | 27 | 9 | 17 | 27 | 8 | 28 | 116 |
| xe.com/currencyconverter | 62 | 9 | 8 |  | 12 | 12 | 103 |
| booking.com | 8 | 17 | 8 | 53 | 8 |  | 94 |
| irs.gov/forms-instructions-and-publications | 10 | 2 | 16 | 19 |  | 15 | 62 |
| timeanddate.com/worldclock | 9 |  | 7 | 8 | 4 | 10 | 38 |
| fda.gov/safety/recalls-market-withdrawals-safety-alerts | 12 |  |  | 24 |  |  | 36 |
| tcd.ie/courses | 12 |  |  | 12 |  |  | 24 |
| catalog.data.gov/dataset | 4 | 2 | 4 | 4 | 4 | 4 | 22 |
| ocw.mit.edu/search | 5 | 6 |  | 6 |  | 1 | 18 |
| regex101.com | 2 | 4 | 2 | 2 | 2 | 6 | 18 |
| ed.ac.uk/studying/undergraduate/degrees |  | 8 |  |  | 8 |  | 16 |
| euronews.com | 3 | 1 | 3 | 4 | 1 | 3 | 15 |
| abebooks.co.uk |  | 3 | 2 | 3 | 3 | 3 | 14 |
| gutenberg.org/ebooks | 4 |  | 1 | 4 | 1 |  | 10 |
| caniuse.com | 2 | 1 | 2 | 1 |  | 2 | 8 |
| canada.ca/en/services/taxes.html | 1 |  |  | 2 | 3 |  | 6 |

Nine of the 25 tests did not pass in every run (ten in one). On this host they all reached the 180 s limit; on the two runners eight did and `fda.gov`'s failed an assertion. A test that did not pass still attaches
what was predicted up to that point, so no page is lost by it. Whether the middleware is why they run long was not measured (there is no run without it).

## Round one, for the record

Round one (`../agreement-round-1/`, 2026-10-25) compared 5 of 6 held-out pages (4 on 153 macOS): Chromium `156.0.8078.4` read 49.5% on DevTools Linux and 72.2% on macOS, `153.0.8010.12` 48.7% and 44.6%. Its pages, builds and
runtime differ from this round's. Its figures stay in `supported-versions.json`.

## The records, and scoring them again

Every fleet record scored against is in `fleet-records.tar.gz` (50 records), with `fleet-records.sha256` and `fleet-job.json`. From `middleware/`:

    python3 agreement/round2_records.py unpack results/agreement-round-2 /tmp/round2-records
    manifest="$PWD/results/agreement-round-2/fleet-records.sha256"
    (cd /tmp/round2-records && sha256sum -c "$manifest")
    python3 agreement/make_freeze.py check results/agreement-round-2/freeze.json --fleet /tmp/round2-records

The passive runs' reports are not committed (the workflow's artifacts expire). With them, `agreement/measure_round.sh` and `agreement/round.py report` make the tables again from the unpacked records; this was checked
on 2026-12-15 and the six `agreement.txt` came out byte for byte.

## Round two re-scored with round three's measure (diagnostic)

**The official round-two figures above are unchanged.** They were measured with the rule frozen at `940b32e`, and `measure.py` from that rule is still how they are made. A11-610 changed the measure for round three:
the fleet's Tab walk is scored only to the end of its first lap, and a stop on Edge's own toolbar and tab strip is outside the page and out of the figure (both are listed: the kinds `second-lap` and `outside-page`,
and a line in `agreement.txt`). This section scores round two's records again with that measure to show what the changes were worth. **These pages have been seen, so this is a diagnostic and not a held-out figure.** A11-608 added a third change, a
page whose test did not finish is scored only as far as it went (below). The "re-scored" columns are A11-610's two changes alone, as that ticket measured them. The "with `not reached` too" columns are all three.

| Playwright | reading | official figure | re-scored | re-scored with `not reached` too (A11-608) | official, second run | re-scored, second run | re-scored with `not reached` too, second run (A11-608) |
|---|---|---|---|---|---|---|---|
| 1.66.0 | DevTools, Linux | **62.4%** (2493 of 3992) | 64.0% (2471 of 3859) | 65.6% (2471 of 3769) | 62.0% (2791 of 4501) | 63.9% (2770 of 4338) | 65.2% (2770 of 4248) |
| 1.66.0 | DevTools, macOS | **62.8%** (2214 of 3525) | 64.7% (2194 of 3392) | 66.1% (2194 of 3317) | 54.8% (1940 of 3543) | 56.8% (1920 of 3380) | 58.1% (1920 of 3305) |
| 1.66.0 | DevTools, ubuntu-latest (control, not listed) | **64.1%** (2261 of 3525) | 66.1% (2241 of 3392) | 67.6% (2241 of 3316) | 63.9% (2265 of 3543) | 66.4% (2244 of 3380) | 67.9% (2244 of 3304) |
| 1.65.1, 1.65.2 | DevTools, Linux | **55.9%** (2230 of 3992) | 57.3% (2210 of 3859) | 58.6% (2210 of 3770) | 67.3% (2699 of 4010) | 69.6% (2677 of 3847) | 71.4% (2677 of 3750) |
| 1.65.1, 1.65.2 | DevTools, macOS | **55.3%** (1951 of 3525) | 56.9% (1930 of 3392) | 58.2% (1930 of 3317) | 57.4% (2035 of 3543) | 59.6% (2016 of 3380) | 61.0% (2016 of 3304) |
| 1.65.1, 1.65.2 | DevTools, ubuntu-latest (control, not listed) | **63.6%** (2242 of 3525) | 65.5% (2222 of 3392) | 67.0% (2222 of 3316) | 58.8% (2238 of 3808) | 60.8% (2217 of 3645) | 63.7% (2217 of 3481) |

**What moved out of the figure.** In each reading's first run, 133 units of 12 pages (the same in all six, since they are the first fleet capture's stops): **37 `outside-page`** and **96 `second-lap`**. Of the 133,
20 to 22 had been agreed and 111 to 113 were misses (all 37 toolbar stops were misses). The figure rises by 1.4 to 2.0 points.

| page | `outside-page` | `second-lap` |
|---|---|---|
| crates.io/search?q=parser | 23 | 63 |
| gutenberg.org/ebooks | 14 | 3 |
| irs.gov, canada.ca, tcd.ie, amtrak.com, ryanair.com, nationwide.co.uk, euronews.com, voanews.com, regex101.com, caniuse.com (3 each) | 0 | 3 |

* The three stops of the second lap on the ten pages without a toolbar walk are the stops that the fleet's walk, and the corpus test's, end on when they see the walk has come round. The prediction has them too, so
  they were mostly agreed, and leave the figure on both sides.
* The fleet's two captures of `crates.io`, `gutenberg.org`, `caniuse.com` and `voanews.com` have the same first lap of the page once the toolbar is taken out, so their `stops` are stable on the fleet's side. `regex101.com`'s
  two captures still differ (an advertisement on the page changed between them).
* Nothing else moves: in all six readings every unit that is not one of the 133 is agreed or missed as before, and no unit is newly missed. What leaves is what the table "The top miss causes, by count" calls group 7 and
  the toolbar stops of group 9 (37 in each reading), and the stops that the walk ended on.

**What `not reached` moved (A11-608).** A page whose test did not finish (its last result is `timedOut` or `failed`) is scored only as far as the stops its prediction reached, and the fleet's later stops are listed as
`not-reached` and are in no figure. The corpus test types after its walk, so where the prediction has no typing either, the fleet's `field` and `typed` units are `not-reached` too. In the first run of each reading, every
unit that leaves was a miss (no agreed unit moves, so the numerators above are the same in both columns). The units that leave, with the stops among them (`field` and `typed` are 7 units: the field and six digits):

| page | 1.66.0 Linux | 1.66.0 macOS | 1.66.0 ubuntu | 1.65 Linux | 1.65 macOS | 1.65 ubuntu |
|---|---|---|---|---|---|---|
| nps.gov/findapark | 61 (54 stops) | 61 (54) | 61 (54) | 61 (54) | 61 (54) | 61 (54) |
| voanews.com | 8 (1 stop) | 7 | 8 (1) | 7 | 7 | 8 (1) |
| regex101.com | 7 | 7 | 7 | 7 | 7 | 7 |
| fda.gov/safety/recalls-market-withdrawals-safety-alerts | 7 | not compared | not compared | 7 | not compared | not compared |
| xe.com/currencyconverter | 7 | 80 (all stops) | 77 | 7 | 80 | 80 |

* **nps.gov**'s test timed out in all twelve runs. Its fleet capture has 150 stops, and its prediction reached 67 or 68. The last of the fleet's stops that the prediction matched is stop 95, so stops 0 to 95 are scored and
  the 54 stops from 96 to 149 are `not reached`, with its `field` and `typed` units: 61 in all six readings, none of them a `no counterpart` miss now. `notReachedFrom` in its status is 96.
* **The other unfinished pages.** `voanews.com`, `regex101.com` and `xe.com` (Linux) timed out as well, and `fda.gov` timed out on this host (Linux) and failed an assertion on the two runners (macOS and `ubuntu-latest`).
  `ed.ac.uk` is not compared at all. `irs.gov` (1.66.0 Linux, first run), `amtrak.com`, `ryanair.com` and `nationwide.co.uk` timed out as well, but nothing of them is `not reached`: each prediction is as long as the
  fleet's lap or longer, and has the typing. On `fda.gov`, `regex101.com` and `xe.com` (Linux) only the typing is `not reached`, and on `voanews.com` it and one stop.
* **`xe.com` on macOS and `ubuntu-latest`** is a page in another banner state (above), so none of its units was in the figure. Its stops are listed as `not reached` all the same, and its `page state` units fall from
  all of its stops to the ones the prediction reached. `round.py` counts `page state` units, so its "not in the figure" line is smaller by that much from round three.
* The figures rise by 1.3 to 1.6 points over A11-610's re-score in the first runs (1.3 to 2.9 in the second; the 1.65 `ubuntu-latest` second run, 60.8% to 63.7%, is the largest).
* **The cut is the stops the prediction reached, and not the stops the test is thought to have reached.** A page whose prediction misses stops before its end loses none of those as `not reached`: the cut is at the last matched stop
  or the predicted length, whichever is further on.

**The commands.** The records are unpacked and checked as above. The passive runs' twelve reports are on the agents host and are **not in the repository** (the workflow's artifacts expired): they are under
`/home/agent/.local/share/a11ign/fleet-records/fj-20261214T233114Z-338ec5/` (`linux/held-out/<build>/devtools-{1,2}/report.json`, and `ci-artifacts/agreement-round-2-devtools-{macos,ubuntu-ci}/held-out/<build>/devtools-{1,2}/report.json`).
With `R` that folder and `<records>` the unpacked records, from `middleware/`, for each build and reading:

    agreement/measure_round.sh results/agreement-round-2/held-out-pages.json <records> <work>/<build> \
        devtools-linux=$R/linux/held-out/<build>/devtools-1/report.json,$R/linux/held-out/<build>/devtools-2/report.json

The figure is the last `all channels:` line of `<work>/<build>/<reading>/agreement.txt`, and the units moved are `outOfFigure` per page in its `agreement.json`.

**Checked first, so that the inputs are the ones scored.** `measure.py` as it was before A11-610 (commit `feace50`, which scores round two as frozen: no record has `leftOpen`) was run over these records and reports for
both builds and all three readings. All twelve `agreement.txt` it wrote (the six figures and the six `agreement-second.txt`) are byte for byte the committed ones. With `measure.py` as it is now, the command above
gives the "with `not reached` too" column and no longer the official one; to make the official figures again, run it from `feace50`. A11-610's own column is the same measure without A11-608's cut.

## What this does and does not say

* It says how often the predicted speech equals the fleet's NVDA, per unit, on these pages on this day. It does not say what a page you have not measured gets.
* The oracle's Edge is 156, and the builds are 160 and 159. No reader's notes were written, so no miss was attributed to that difference.
* Nothing in the runtime was changed against these pages. The one tool changed after the freeze is `agreement/round2_records.py`, which the freeze does not name: it now records sweeps and unfinished tests and groups the
  misses. It changes no figure.
* CI: one run of `agreement-round-2.yml` (ubuntu 54 minutes, macOS 59 at 10x: **644 weighted minutes**).
