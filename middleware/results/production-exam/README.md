**FAIL.** On 28 fresh pages the two judged readings (Linux, frozen copies) are 91.1% (Chromium 160) and 90.2% (159), but one failure class, `unexplained, stops`, is 3.7% of the units on each, over the 2% bar.

# The production exam: Foresay agreement on fresh held-out pages (A11-641)

The question, fixed in [`rule.md`](rule.md) before any candidate was opened: at least 90% word agreement on 20 or more pages nobody had seen, and no failure class above 2%. Foresay was read at
`main`'s `0dfdcdc5` (`middleware/runtime` and `src` unchanged since). The fleet read each page twice on 2026-12-16 (NVDA 2026.1.1, Edge 156.0.4314.42, Windows 26300.9711).

## The bars

| bar | verdict | what the figures say |
|---|---|---|
| at least 90% word for word (Linux, frozen) | met on both | 91.1% (4007 of 4399) and 90.2% (3969 of 4399). **This depends on a fix made after the freeze**, see below |
| no class above 2% of a reading's units | **not met** on both | `unexplained, stops`: 162 of 4399 units, 3.7% |
| 20 or more compared pages | met | 28 of 29 (`adelaide.edu.au` is in another page state: its banner was closed for the fleet and open for Foresay) |
| run-to-run spread within 2 points | met | 0.1 points. Foresay read each side once, so this compares the two fleet captures only (91.2% and 90.4% against the second) |

**`space.com` should have been dropped.** Both fleet captures walked a browser "Network error" page. The address check did not see it, so it counts among the 28 compared pages (2 units, both missed).

**The window-title fix.** The rule drops a page whose two captures differ in address or title. The driver compared the browser *window's* title, so 5 pages were flagged only because one box had a second tab open
("… and 1 more page - Profile 1 - Microsoft Edge"). The page titles were the same, and the driver now strips the browser's words. The fix came after the captures and before the full set was first scored (a trial on part of it had run). Had those 5 stayed out
(`bristol.gov.uk`, `nottingham.ac.uk`, `auckland.ac.nz`, `halfords.com`, `space.com`), the figures would be **89.5% and 88.5%** on 23 pages: the figure bar would not be met either. The verdict is FAIL both ways.

## The figures

| Chromium | reading | pages | **without** `fleet-differs` (the bar) | with `fleet-differs` | with the pressed-open lists counted too | the fleet against itself |
|---|---|---|---|---|---|---|
| 160.0.8195.19 | frozen, Linux | 28 | **91.1%** (4007 of 4399) | 89.7% (4049 of 4513) | 89.1% (5135 of 5763) | 97.5% |
| 159.0.8154.6 | frozen, Linux | 28 | **90.2%** (3969 of 4399) | 88.9% (4011 of 4513) | 88.7% (5112 of 5763) | 97.5% |
| 160.0.8195.19 | live, Linux | 21 | 90.6% (2765 of 3052) | 90.0% (2795 of 3105) | 87.6% (3654 of 4169) | 98.3% |
| 159.0.8154.6 | live, Linux | 21 | 88.4% (2770 of 3134) | 86.3% (2801 of 3245) | 85.7% (3641 of 4251) | 96.6% |
| 159.0.8154.6 | live, macOS | 22 | 79.6% (2534 of 3185) | 77.8% (2564 of 3294) | 76.2% (3327 of 4369) | 96.7% |
| 160.0.8195.19 | live, macOS | not measured | | | | |

The live readings are reported, not judged. Eight pages are not compared on them: the banner was closed for the fleet, which read the copy, and open on the live site. On the same 21 pages, frozen and live are
90.8% and 90.6% (160), 89.5% and 88.4% (159).

**macOS is under the bar and incomplete.** 159 scored 79.6% on 22 pages, with four classes over 2%: `unexplained, stops` 9.0% (half on `evo.com`), `no counterpart, stops` 2.6%, `no counterpart, links` 2.5% and an empty
load sweep 2.2% (`evo.com`). The pages are the live ones as a GitHub runner is served them, not the copies the fleet read, so this is not a like-for-like drop from Linux. With one build alone the scorer cannot split
out `chromium build` misses. Chromium 160 was read on half the pages only: GitHub gave its other shard no runner in four starts of the workflow ([`macos-run.txt`](macos-run.txt)), and half the pages cannot meet
the 20-page condition, so it is not reported. The figures are in [`macos-bars.txt`](macos-bars.txt) and [`macos-causes.txt`](macos-causes.txt).

## The class over 2%, page by page

`unexplained, stops`: 162 units on 20 pages, the same units on both builds. **122 of them are Foresay's: 2.8% of the 4399 units, against 3.7% raw. That is still over the 2% bar.**

| whose | units | share of 4399 | what it means |
|---|---|---|---|
| **Foresay** | **122** | **2.8%** | the fleet was on the same page, and Foresay told it differently |
| walk start | 18 | 0.4% | the same page, but the fleet's Tab walk started beyond a cookie banner (`warwick.ac.uk`) or a code editor (`jsonformatter.org`) that keeps Tab, where an earlier probe had left focus |
| fleet page state | 22 | 0.5% | per its own capture the fleet saw something else: a panel its probe had opened, or (`space.com`) a browser error page |
| all | 162 | 3.7% | |

A walk that started elsewhere is not one of the plain cases of page state (an open panel, a banner, a redirect). Counted as Foresay's instead, Foresay's share is 140 units, 3.2%.

**How each unit was judged.** From the fleet's capture: what its probe pressed open, the dialog and tabbable counts before and at the Tab walk, and what the walk itself reads as `expanded`. Then, because the capture
cannot say what the page does on its own, each untouched frozen copy was walked with Tab in the reading's Chromium (160, headless, 1008x729). A unit is page state only where one of the two shows the fleet's page differed;
where neither shows it, it is Foresay's. That second walk is a diagnostic made after the figures, in a different browser from the fleet's Edge, and it changes no figure. Every unit and its verdict is in
[`unexplained-stops.md`](unexplained-stops.md).

| page | class units | fleet page state | walk start | Foresay | evidence |
|---|---|---|---|---|---|
| `evo.com` | 54 | 0 | 0 | 54 | The walk reads the menu button `collapsed` and nothing `expanded`. The dialog it reports was open at load too. |
| `blm.gov` | 17 | 1 | 0 | 16 | The probe left the gov banner open (1). The 8 nav links read `expanded` on the untouched copy too. |
| `warwick.ac.uk` | 11 | 0 | 11 | 0 | Cookie banner open throughout. The walk started past it and never entered it; the untouched copy's Tab never leaves it, as Foresay says. |
| `wunderground.com` | 11 | 4 | 0 | 7 | The probe pressed the Settings panel open and the walk goes through its items. The `button`/`pane` rows are a role difference. |
| `judiciary.uk` | 10 | 3 | 0 | 7 | The probe pressed the search form open; the walk goes into it. |
| `uq.edu.au` | 9 | 0 | 0 | 9 | Nothing pressed, no dialog, nothing `expanded`. |
| `quantamagazine.org` | 8 | 0 | 0 | 8 | Nothing pressed. One `Login … expanded` could not be checked and is counted as Foresay. |
| `medicare.gov` | 7 | 3 | 0 | 4 | The gov banner was pressed open, and the walk reads `Menu` `expanded` where the untouched copy is closed. |
| `jsonformatter.org` | 7 | 0 | 7 | 0 | The page focuses its code editor, which keeps Tab. The fleet's walk started above it; Foresay starts inside and predicts Tab leaving it, which neither browser does (a Foresay fault this class cannot separate). |
| `uspto.gov` | 6 | 1 | 0 | 5 | The probe pressed the gov banner open. |
| `eeoc.gov` | 6 | 6 | 0 | 0 | The probe pressed five disclosures open; the walk goes through the open `About EEOC` panel. |
| `arizona.edu` | 3 | 0 | 0 | 3 | Nothing pressed, nothing `expanded`. |
| `bath.ac.uk` | 3 | 1 | 0 | 2 | The probe pressed `Transcript` open. The carousel rows show no panel. |
| `nottingham.ac.uk` | 2 | 0 | 0 | 2 | Nothing pressed, nothing `expanded`. |
| `auckland.ac.nz/en.html` | 2 | 0 | 0 | 2 | Nothing pressed, nothing `expanded`. |
| `space.com` | 2 | 2 | 0 | 0 | **The fleet's walk is on a browser "Network error" page, in both captures.** |
| `york.ac.uk` | 1 | 1 | 0 | 0 | The walk reads `Locations` `expanded`; the untouched copy is closed. |
| `webstaurantstore.com` | 1 | 0 | 0 | 1 | No panel behind the row. |
| `halfords.com` | 1 | 0 | 0 | 1 | The consent banner is open in both; no state difference. |
| `wordhippo.com` | 1 | 0 | 0 | 1 | Nothing pressed, nothing `expanded`. |
| **all 20** | **162** | **22** | **18** | **122** | |

**What Foresay's 122 are, by kind** (element and situation):

| kind | units | pages (most on one) | NVDA's words against Foresay's |
|---|---|---|---|
| the focused element is off screen, otherwise the same element (link 72, button 5, radio 1) | 78 | 10 (35) | only NVDA says `off screen`; 11 of these also differ in list position |
| buttons in a list whose items hold a button and a link in turn | 17 (and the 11 above) | 1 | `N of M`: Foresay's M is about twice NVDA's (10 → 22, 11 → 25) |
| another element is told at that place | 13 | 8 (3) | order or reachability, not wording |
| menu links with a popup state | 8 | 1 | `expanded` against `collapsed`; the untouched copy reads `expanded` in a real Chromium |
| menu buttons told as a pane | 5 | 1 | `button`, `N of M` against `pane` with no position |
| an edit field | 1 | 1 | Foresay adds a hint NVDA does not say |

Of the 78 `off screen` units, the untouched-copy walk shows: 37 the element stays outside the viewport after focus (closed off-canvas menus and the like); 15 it is outside at the key press and inside 150 ms later
(the scroll is still under way when NVDA reads); 5 inside the viewport, cause not found; 21 the element was not matched by name.

The committed code (`production_exam.py`) labels the whole class "fleet page state", because 85 of its units are on pages where the two captures disagreed on at least one stop. The page-by-page reading above replaces
that label: a unit of this class is one both captures say the same way. The code was left as frozen.

`no counterpart, stops` is also over 2% on the live 159 reading alone (84 units, 2.7%, 57 of them `medicare.gov`, where the two captures disagree on 58 stops). It is 0.9% frozen: by the rule, fleet page state.

Every class of every reading is in [`bars.txt`](bars.txt) and [`causes.txt`](causes.txt). Also worth a look, under 2%: on `mortgagecalculator.org` Foresay 159 says nothing for stops 160 predicts (31.9% against
72.2% frozen).

## Each page

Linux, each side and build (macOS 159 per page is in its `misses.json`):

| page | frozen 160 | frozen 159 | live 160 | live 159 |
|---|---|---|---|---|
| https://www.bristol.gov.uk/ | 100.0% (325 of 325) | 100.0% (325 of 325) | not compared | not compared |
| https://www.uspto.gov/ | 93.4% (114 of 122) | 93.4% (114 of 122) | 93.4% (114 of 122) | 92.6% (113 of 122) |
| https://www.medicare.gov/ | 60.3% (73 of 121) | 61.2% (74 of 121) | 75.0% (24 of 32) | 22.8% (26 of 114) |
| https://www.judiciary.uk/ | 79.2% (76 of 96) | 79.2% (76 of 96) | not compared | not compared |
| https://www.blm.gov/ | 87.8% (130 of 148) | 87.8% (130 of 148) | 83.8% (124 of 148) | 83.8% (124 of 148) |
| https://www.copyright.gov/ | 93.0% (213 of 229) | 93.0% (213 of 229) | 93.0% (213 of 229) | 93.0% (213 of 229) |
| https://www.eeoc.gov/ | 90.5% (95 of 105) | 90.5% (95 of 105) | 90.5% (95 of 105) | 90.5% (95 of 105) |
| https://adelaide.edu.au/ | not compared | not compared | not compared | not compared |
| https://www.uq.edu.au/ | 95.2% (179 of 188) | 95.2% (179 of 188) | 95.2% (179 of 188) | 95.2% (179 of 188) |
| https://www.nottingham.ac.uk/ | 97.7% (167 of 171) | 97.7% (167 of 171) | 97.7% (167 of 171) | 97.1% (166 of 171) |
| https://www.auckland.ac.nz/en.html | 98.7% (225 of 228) | 98.7% (225 of 228) | 95.6% (218 of 228) | 95.6% (218 of 228) |
| https://warwick.ac.uk/ | 50.0% (11 of 22) | 50.0% (11 of 22) | 50.0% (11 of 22) | 50.0% (11 of 22) |
| https://www.york.ac.uk/ | 93.1% (244 of 262) | 93.1% (244 of 262) | not compared | not compared |
| https://www.arizona.edu/ | 82.0% (141 of 172) | 82.0% (141 of 172) | 82.0% (141 of 172) | 80.8% (139 of 172) |
| https://www.bath.ac.uk/ | 94.5% (103 of 109) | 94.5% (103 of 109) | not compared | not compared |
| https://www.webstaurantstore.com/ | 96.6% (84 of 87) | 96.6% (84 of 87) | 95.4% (83 of 87) | 95.4% (83 of 87) |
| https://www.wickes.co.uk/ | 99.1% (214 of 216) | 99.1% (214 of 216) | 97.7% (211 of 216) | 97.7% (211 of 216) |
| https://www.toolstation.com/ | 100.0% (214 of 214) | 100.0% (214 of 214) | 94.4% (202 of 214) | 94.4% (202 of 214) |
| https://www.evo.com/ | 63.1% (135 of 214) | 58.9% (126 of 214) | 59.3% (127 of 214) | 65.0% (139 of 214) |
| https://www.halfords.com/ | 97.2% (35 of 36) | 97.2% (35 of 36) | 97.2% (35 of 36) | 97.2% (35 of 36) |
| https://www.space.com/ | 0.0% (0 of 2) | 0.0% (0 of 2) | 0.0% (0 of 2) | 0.0% (0 of 2) |
| https://www.quantamagazine.org/ | 85.0% (226 of 266) | 85.7% (228 of 266) | not compared | not compared |
| https://www.aa.com.tr/en | 98.6% (70 of 71) | 95.8% (68 of 71) | 83.1% (59 of 71) | 80.3% (57 of 71) |
| https://www.sbs.com.au/news | 98.5% (390 of 396) | 98.2% (389 of 396) | 99.0% (392 of 396) | 98.2% (389 of 396) |
| https://www.mortgagecalculator.org/ | 72.2% (52 of 72) | 31.9% (23 of 72) | 70.8% (51 of 72) | 70.8% (51 of 72) |
| https://www.caniemail.com/ | 95.9% (116 of 121) | 95.9% (116 of 121) | 95.9% (116 of 121) | 95.9% (116 of 121) |
| https://www.wordhippo.com/ | 99.3% (144 of 145) | 99.3% (144 of 145) | not compared | not compared |
| https://www.wunderground.com/ | 67.3% (37 of 55) | 67.3% (37 of 55) | not compared | not compared |
| https://jsonformatter.org/ | 94.2% (194 of 206) | 94.2% (194 of 206) | 98.5% (203 of 206) | 98.5% (203 of 206) |

## The pages, and how they were taken

160 candidates, 32 in each of five categories, no two on one host, none seen before ([`candidates.json`](candidates.json)).

| dropped | candidates |
|---|---|
| not resolved from two fleet boxes | 8 |
| redirects to another host (2) or another page (3) | 5 |
| not opened | 2 |
| fewer than 10 tab stops or no text field | 71 |
| passed, and not needed for the 40 | 34 |
| of the 40: the copy failed the gate | 10 |
| of the 40: needs a login (`lwn.net`, a password field) | 1 |
| **the exam's pages** | **29** (education 8, gov 7, commerce 5, app-like 5, news 4) |

3 selected pages are kept under another final address of the same page. The selection is short of pages with tables and long lists. Each drop's reason is in
[`held-out-pages.json`](held-out-pages.json).

## Frozen, run, and changed after

* [`freeze.json`](freeze.json): commit `be30e20`, named 2026-12-16T13:01:11Z, before the fleet job was submitted (13:01:17Z).
* **Fleet:** job `fj-20261216T130117Z-298e9a`, 29 pages × 2 passes on 10 boxes, 13:01:21Z to 13:38:00Z, 58 of 58 captured, none failed, no page differing between its captures ([`boxes.md`](boxes.md),
  [`fleet-job.json`](fleet-job.json)).
* **Linux readings:** 13:01:55Z to 13:48:12Z, one at a time, 4 workers.
* **Changed after the freeze**, none in the runtime or the measure: `production_exam.sh` (the live readings looked for their page list in the wrong folder and failed before reading anything; the macOS scoring,
  never run before, now stands the live Linux reading beside it, which the scorer needs, and takes it out again), `production_exam.py` (the window title, above; a class the frozen side lacks is now called the
  fleet's on a live side, as the rule says), `frozen_pages.py` (the check that no file holds the server's address now reads subfolders), `round.py` (the exam's figures take their own place in
  `supported-versions.json`, between rounds four and five).
* The two-box resolution ran a PowerShell script through Ansible instead of one `win_uri` call per address, which hung.
* The figures are of `0dfdcdc5`. `main` has moved since (pull request 101, a change to what a focused control shows), and nothing here measures that.
