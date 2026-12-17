**PASS on Linux (frozen)** on 22 compared fresh pages: **94.3%** (Chromium 160) and **94.0%** (159), over the 90% bar, and no class above 2% of a reading's units **counting only the units judged Foresay's own**
(worst: `chromium build, stops`, 0.2% on 160 and 0.0% on 159). **Counting the 70 units judged `walk start` (`shopbop.com`) the class `chromium build, stops` is 2.4% and 2.2%, over the bar.** macOS (live) does not meet the
90% bar: 88.2% and 87.4%. The first 160 candidates gave too few pages, and 141 more were added before the freeze (below).

# The third production exam: Foresay agreement on fresh held-out pages at 1920x1080 (A11-665)

The question, fixed in [`rule.md`](rule.md) before any candidate was opened: at least 90% word agreement on 20 or more pages nobody had seen, and no failure class above 2%, counting the units judged Foresay's own.
The fleet read each page twice on 2026-12-17 (NVDA 2026.1.1, Edge 156.0.4314.42, Windows 26300.9711) at its 1920x1080 window. Foresay was read at the exam commit `15bf6a4` (`middleware/runtime` and `src` as they are
there, `main` at `e8a8fa5` after #119), each page at the viewport its own fleet records give.

## The bars

| bar | verdict | what the figures say |
|---|---|---|
| at least 90% word for word (Linux, frozen) | **met** on both | 94.3% (3032 of 3214) and 94.0% (3021 of 3214) |
| no class above 2% of a reading's units, Foresay's own | **met** on both | `chromium build, stops`: 78 of 3214 (2.4%) on 160 and 71 (2.2%) on 159 as counted by the measure; judged unit by unit, 8 (0.2%) and 1 (0.0%) are Foresay's own. **The other 70 are `walk start`** ([`unexplained-stops.md`](unexplained-stops.md)) |
| 20 or more compared pages | met | 22 of 24: `mt.gov` (a banner open for the fleet, dismissed for Foresay) and `payless.com` (the other way round) are not compared |
| run-to-run spread within 2 points | met | 1.9 points on both. Foresay read each side once, so this compares the two fleet captures only |
| macOS (live), judged against the same bar and reported beside | **not met** | 88.2% (2834 of 3214) and 87.4% (2809 of 3214); `chromium build, stops` 2.3% and 2.9% |

**One page decides the class.** 70 of the 78 units are `shopbop.com`: the untouched copy opens an email sign-up dialog that holds Tab, the fleet's capture shows no dialog, and its walk begins at the skip link. Every stop
after is one place off. The rule says the fleet's walk began past a banner that keeps Tab is `walk start`, not Foresay's, and that the first line says when counting it would take a class over 2%. It does. The rule's own
verdict is therefore a PASS, and a reader who counts every unit gets a FAIL on the class bar; the figures for both are above.

## The figures

Each figure is without `fleet-differs` (the bar). The fleet against itself is 96.7% (3214 of 3322 units).

| Chromium | reading | pages | figure | with `fleet-differs` | the fleet against itself |
|---|---|---|---|---|---|
| 160.0.8195.19 | **frozen, Linux, 8 shards** | 22 | **94.3% (3032 of 3214) | 92.0% | 96.7% |
| 159.0.8154.6 | **frozen, Linux, 8 shards** | 22 | **94.0% (3021 of 3214) | 91.8% | 96.7% |
| 160.0.8195.19 | live, macOS, 4 shards | 22 | 88.2% (2834 of 3214) | 85.7% | 96.7% |
| 159.0.8154.6 | live, macOS, 4 shards | 22 | 87.4% (2809 of 3214) | 85.0% | 96.7% |

There is no old-walk reading and no live Linux reading, by the rule. The macOS reading is scored beside the frozen Linux one (the driver's measure needs a Linux reading of the same pages beside it).
It is the live page against the fleet's capture of the saved copy, so the pages that moved read worse on macOS (`inquirer.com`, `reason.com`: 100% on the copy and 64 to 65% live).

## Each class, share of units (frozen, Linux)

Every class of every reading is in [`bars.txt`](bars.txt) and [`causes.txt`](causes.txt). Shares of the 3214 units of a reading, 160 / 159:

| class | 160 | 159 |
|---|---|---|
| `chromium build, stops` | 78 (2.4%) | 71 (2.2%) |
| `no counterpart, links` | 20 (0.6%) | 20 (0.6%) |
| `unexplained, stops` | 20 (0.6%) | 20 (0.6%) |
| `no counterpart, stops` | 3 (0.1%) | 3 (0.1%) |

`page state` units (595 on 160) are outside the figure and outside every class.

## The stops table

`unexplained, stops` and `no counterpart, stops`, page by page (the same on both builds). Neither class is near 2%. None is judged unit by unit, since the bar asks that only of a class over 2%.

| page | `unexplained, stops` | `no counterpart, stops` | what the units are |
|---|---|---|---|
| `nebraska.gov` | 3 | 0 | The fleet's Edge says `Not secure` and `Edge Secure Network is Connected` (its own chrome); then the walk is out of step. |
| `idaho.gov` | 6 | 0 | `off screen` said by NVDA alone on five links, and `I am disabled` `collapsed` against `expanded`. |
| `frostburg.edu` | 4 | 0 | `Skip to Main Navigation` against `Skip to Main Content`, and `off screen` said by NVDA alone on three links. |
| `lordandtaylor.com` | 6 | 1 | Foresay says `invisible` for links NVDA reads plainly. |
| `koreaherald.com` | 1 | 1 | |
| `schneier.com` | 0 | 1 | |
| **all** | **20** | **3** | |

## The pages, and how they were taken

160 candidates were nominated first, 32 in each of five categories, no two on one host, none seen before ([`candidates.json`](candidates.json)). They gave 23 pages before the gate and the login check, too few to freeze 22 after them, so **141 candidates were added before any of them was resolved or opened** (40 commerce, 33 news, 40 app-like, 14 gov, 14 education), as the rule allows: 301 in all.

| dropped | candidates |
|---|---|
| not resolved from two fleet boxes (an answer of 400 or more counts as none) | 112 |
| differs between the two boxes | 2 |
| redirects to another host or another page | 37 |
| host is one the emulator was fitted or fixed on | 12 |
| fewer than 10 tab stops or no text field | 80 |
| not opened | 1 |
| kept by the DOM test and not taken (over its category's quota of 8) | 19 |
| of the 38 selected: the copy failed the gate | 5 |
| of the 38 selected: needs a login | 0 |
| of the 33 that passed: over the first 24 | 9 |
| **the exam's pages** | **24** (gov 7, education 7, news 6, commerce 4) |

**The selection has no app-like page among the 24.** The rule takes the first 24 that pass the gate in the selection's order, which lists a category after another, so the app-like pages (the 8 selected, after the 24th) came after it.
This is a limit of the sample: the verdict says nothing of app-like pages. No page was dropped after the capture: no URL mismatch, no browser error page, no page differing between its captures.

## Frozen, run, and changed after

* [`freeze.json`](freeze.json): commit `1d3668a`, named 2026-12-17T11:14:06Z, before the fleet job was submitted (11:14:19Z).
* **Fleet:** job `fj-20261217T111419Z-2d3e5b`, 24 pages x 2 passes on 10 boxes, 48 of 48 captured, no second job ([`boxes.md`](boxes.md), [`fleet-job.json`](fleet-job.json)). Every record reads `windowSize` 1920x1080 and `devicePixelRatio` 1.
* **Linux readings:** 11:52:52Z to 11:56:40Z, both builds, 8 shards each side by side, one reading of each. Nothing was read again to chase a pass (the first start, 11:51Z, failed before any page was read: see below).
* **macOS:** run 50046198419, 2 builds x 4 shards, started 11:51Z, every job got a runner ([`macos-run.txt`](macos-run.txt)).
* **Changed after the exam commit** (`15bf6a4`), all in the driver and none read by a figure: `production_exam.py` takes 24 pages and freezes with 22 for this exam (before the freeze); `production_exam.sh` gives each
  shard's copy of the suite its own local-server port (the first start failed because eight shards all used 4173: no page had been read) and scores macOS beside the frozen Linux reading, as this exam reads no live one
  (after the freeze). Nothing in `middleware/runtime` or `middleware/src` changed after the exam commit.
* The unit-by-unit verdicts used the fleet's captures and a Tab walk of each untouched copy in Chromium 160, headless, 1920x1009, made after the figures. It changes none of them.

## Each page

| page | frozen 160 | frozen 159 | macOS 160 | macOS 159 |
|---|---|---|---|---|
| https://www.utah.gov/index.html | 88.9% (24 of 27) | 88.9% (24 of 27) | 81.5% (22 of 27) | 81.5% (22 of 27) |
| https://www.nebraska.gov/ | 96.9% (127 of 131) | 96.9% (127 of 131) | 92.4% (121 of 131) | 92.4% (121 of 131) |
| https://www.virginia.gov/ | 100.0% (209 of 209) | 100.0% (209 of 209) | 99.0% (207 of 209) | 99.0% (207 of 209) |
| https://www.alabama.gov/ | 100.0% (183 of 183) | 99.5% (182 of 183) | 99.5% (182 of 183) | 99.5% (182 of 183) |
| https://mt.gov/ | not compared | not compared | not compared | not compared |
| https://idaho.gov/ | 95.2% (199 of 209) | 95.2% (199 of 209) | 78.5% (164 of 209) | 78.5% (164 of 209) |
| https://georgia.gov/ | 100.0% (135 of 135) | 99.3% (134 of 135) | 87.4% (118 of 135) | 87.4% (118 of 135) |
| https://www.regent.edu/ | 38.5% (10 of 26) | 38.5% (10 of 26) | 38.5% (10 of 26) | 38.5% (10 of 26) |
| https://www.nd.edu/ | 100.0% (42 of 42) | 71.4% (30 of 42) | 69.0% (29 of 42) | 69.0% (29 of 42) |
| https://www.marshall.edu/ | 100.0% (13 of 13) | 100.0% (13 of 13) | 100.0% (13 of 13) | 100.0% (13 of 13) |
| https://www.towson.edu/ | 98.9% (184 of 186) | 99.5% (185 of 186) | 98.9% (184 of 186) | 98.9% (184 of 186) |
| https://www.tamu.edu/ | 97.3% (36 of 37) | 97.3% (36 of 37) | 97.3% (36 of 37) | 97.3% (36 of 37) |
| https://frostburg.edu/ | 97.0% (194 of 200) | 96.5% (193 of 200) | 97.0% (194 of 200) | 97.0% (194 of 200) |
| https://www.carleton.edu/ | 100.0% (177 of 177) | 100.0% (177 of 177) | 98.3% (174 of 177) | 96.6% (171 of 177) |
| https://www.abebooks.com/ | 100.0% (138 of 138) | 100.0% (138 of 138) | 97.1% (134 of 138) | 97.8% (135 of 138) |
| https://www.shopbop.com/ | 56.7% (106 of 187) | 56.1% (105 of 187) | 44.4% (83 of 187) | 43.9% (82 of 187) |
| https://lordandtaylor.com/ | 93.0% (281 of 302) | 95.7% (289 of 302) | 82.8% (250 of 302) | 82.5% (249 of 302) |
| https://payless.com/ | not compared | not compared | not compared | not compared |
| https://www.inquirer.com/ | 100.0% (70 of 70) | 100.0% (70 of 70) | 64.3% (45 of 70) | 64.3% (45 of 70) |
| https://www.thenation.com/ | 87.5% (7 of 8) | 87.5% (7 of 8) | 87.5% (7 of 8) | 87.5% (7 of 8) |
| https://www.koreaherald.com/ | 92.5% (270 of 292) | 90.8% (265 of 292) | 86.0% (251 of 292) | 86.6% (253 of 292) |
| https://www.schneier.com/ | 99.4% (332 of 334) | 99.7% (333 of 334) | 99.7% (333 of 334) | 92.8% (310 of 334) |
| https://krebsonsecurity.com/ | 94.9% (243 of 256) | 94.9% (243 of 256) | 94.9% (243 of 256) | 94.9% (243 of 256) |
| https://reason.com/ | 100.0% (52 of 52) | 100.0% (52 of 52) | 65.4% (34 of 52) | 65.4% (34 of 52) |


## Limits

One run of each reading. Foresay's spread is not measured, only the fleet's two captures'. 22 of 24 pages are compared. No app-like page. The one page that decides the class bar is judged `walk start` on the evidence of one
untouched copy walked once and the fleet's transcript; a reader who judges it otherwise gets a FAIL. The live macOS figures move with the pages.
