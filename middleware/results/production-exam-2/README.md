**FAIL.** On 25 compared fresh pages the two judged readings (Linux, frozen copies, new walk) are **88.6%** (Chromium 160) and **88.7%** (159), under the 90% bar, and `unexplained, stops` is 8.4% of the units, **5.1% of them
Foresay's own** (bar 2%).

# The second production exam: Foresay agreement on fresh held-out pages (A11-642)

The question, fixed in [`rule.md`](rule.md) before any candidate was opened: at least 90% word agreement on 20 or more pages nobody had seen, and no failure class above 2%, counting the units judged Foresay's own.
Foresay was read at `main`'s `10e9c3b` (`middleware/runtime` and `src` as they are there), after #103, #104 and #105. The fleet read each page twice on 2026-12-16 (NVDA 2026.1.1, Edge 156.0.4314.42, Windows 26300.9711).

## The bars

| bar | verdict | what the figures say |
|---|---|---|
| at least 90% word for word (Linux, frozen, new walk) | **not met** on both | 88.6% (3145 of 3548) and 88.7% (3147 of 3548) |
| no class above 2% of a reading's units, Foresay's own | **not met** on both | `unexplained, stops`: 299 of 3548 units (8.4%), 182 of them Foresay's (5.1%) |
| 20 or more compared pages | met | 25 of 29: on 4 the fleet closed a consent banner that was open for Foresay |
| run-to-run spread within 2 points | met | 0.0 points. Foresay read each side once, so this compares the two fleet captures only |

**Two pages decide most of it.** `sfgate.com` (150 units, Foresay's) and `wikipedia.org` (111 units, fleet page state) hold 261 of the class's 299. Without `sfgate.com` the class would be 0.9% Foresay's own. The figure is
read as the rule fixed it, with page-state units in it: leaving the 117 page-state units of the class out as well would give 91.7%, which is not the rule's figure and would change no verdict, since the class bar fails.

## The figures

Each figure is without `fleet-differs` (the bar).

| Chromium | reading | pages | figure | with `fleet-differs` | the fleet against itself |
|---|---|---|---|---|---|
| 160.0.8195.19 | **frozen, Linux, new walk** | 25 | **88.6%** (3145 of 3548) | 88.4% | 97.5% |
| 159.0.8154.6 | **frozen, Linux, new walk** | 25 | **88.7%** (3147 of 3548) | 88.5% | 97.5% |
| 160.0.8195.19 | frozen, Linux, old walk | 25 | 84.9% (3014 of 3548) | 84.8% | 97.5% |
| 159.0.8154.6 | frozen, Linux, old walk | 25 | 84.8% (3008 of 3548) | 84.5% | 97.5% |
| 160.0.8195.19 | live, Linux, new walk | 22 | 81.9% (2246 of 2741) | 82.0% | 97.3% |
| 159.0.8154.6 | live, Linux, new walk | 22 | 81.5% (2234 of 2741) | 81.5% | 97.3% |
| 160.0.8195.19 | live, macOS, new walk | 23 | 73.1% (2134 of 2920) | 73.2% | |
| 159.0.8154.6 | live, macOS, new walk | 23 | 77.1% (2171 of 2815) | 77.2% | |

The live readings are reported, not judged. On the same 22 pages, frozen and live are 86.0% and 81.9% (160), 86.1% and 81.5% (159). **macOS does not meet the bar either.**

**The walk.** The new walk goes on to 150 stops (#103); the old one stopped once the focus came round. On the same copies, builds and runtime the new walk reads 3.7 and 3.9 points higher. A11-641's 91.1% / 90.2% was
read with the old walk, on other pages.

## `unexplained, stops`, page by page (frozen, judged)

The same 299 units on both builds. Every unit and its verdict is in [`unexplained-stops.md`](unexplained-stops.md).

| whose | units | share of 3548 |
|---|---|---|
| **Foresay** | **182** | **5.1%** |
| walk start | 0 | 0.0% |
| fleet page state | 117 | 3.3% |
| all | 299 | 8.4% |

| page | class units | fleet page state | walk start | Foresay | evidence |
|---|---|---|---|---|---|
| `sfgate.com` | 150 | 0 | 0 | 150 | The consent banner keeps Tab on both sides, and its controls are in view. NVDA says `off screen` for every one; Foresay does not. The cause was not found. |
| `wikipedia.org` | 111 | 111 | 0 | 0 | The probe pressed the language list open; the walk goes through it. On the untouched copy the button is collapsed, as Foresay says. |
| `validator.w3.org` | 10 | 0 | 0 | 10 | Foresay says `off screen` for the options; they are in view, and NVDA does not say it. |
| `qld.gov.au` | 9 | 0 | 0 | 9 | `off screen` said by NVDA alone. The walk reads `Menu` `collapsed`. |
| `lancaster.ac.uk` | 7 | 1 | 0 | 6 | The probe pressed `Toggle Menu` open (1). The others are `off screen` said by NVDA alone. |
| `sam.gov` | 6 | 3 | 0 | 3 | The probe pressed `Show Details` open (3). A first stop with the alert's text, and two skip links `off screen`. |
| `bing.com` | 2 | 2 | 0 | 0 | The fleet's news carousel was at its end; the untouched copy's is at its start, as Foresay says. |
| `swansea.ac.uk` | 1 | 0 | 0 | 1 | One skip link `off screen`. |
| `leeds.gov.uk` | 1 | 0 | 0 | 1 | One button `off screen`. |
| `liverpool.gov.uk` | 1 | 0 | 0 | 1 | One link `off screen`. |
| `wa.gov` | 1 | 0 | 0 | 1 | A `Dismiss` button told as `section`. |
| **all 11** | **299** | **117** | **0** | **182** | |

**What Foresay's 182 are, by kind.**

| kind | units | pages |
|---|---|---|
| NVDA says `off screen` and Foresay does not; the element is in view on the untouched copy (a consent banner that keeps Tab) | 150 | `sfgate.com` |
| the same, on other pages: in view (4), scrolled into view just after the key press (13), outside the viewport throughout (4) | 21 | `qld.gov.au`, `lancaster.ac.uk`, `sam.gov`, `leeds.gov.uk`, `liverpool.gov.uk`, `swansea.ac.uk` |
| Foresay says `off screen` and NVDA does not | 10 | `validator.w3.org` |
| another element or role is told | 1 | `wa.gov` |

The first kind's cause was not found. The committed code (`production_exam.py verdict`) labels the whole class "Foresay's" by the fleet's self-agreement alone; the unit-by-unit reading above replaces that label.

A `walk.ts` effect, not a class of the new walk: under the old walk the largest class is `past the end of the predicted walk, the test finished` (336 units, 9.5%), with `no counterpart, stops` next (95, 2.7%)
([`old-walk/bars.txt`](old-walk/bars.txt)).

## Every class

Frozen (judged), each build the same unless two numbers: `unexplained, stops` 299 (8.4%, above); `no counterpart, stops` 37 (1.0%); `unexplained, formFields` 19 (0.5%); `no counterpart, formFields` 12 (0.3%);
`unexplained, links` 10 (0.3%); every other class is 5 units or fewer. No other class is over 2% on a frozen reading, so no other class has a unit-by-unit file.

Over 2% on a side that is not judged, not split unit by unit:

| reading | class | units | share |
|---|---|---|---|
| live, Linux, both builds | `unexplained, stops` | 289 of 2741 | 10.5% |
| live, Linux, both builds | `no counterpart, stops` | 125 of 2741 | 4.6% |
| macOS 160 | `unexplained, stops` | 225 of 2920 | 7.7% |
| macOS 160 | `chromium build, stops` | 157 of 2920 | 5.4% |
| macOS 160 | `no counterpart, stops` | 147 of 2920 | 5.0% |
| macOS 159 | `unexplained, stops` | 197 of 2815 | 7.0% |
| macOS 159 | `chromium build, stops` | 151 of 2815 | 5.4% |
| macOS 159 | `no counterpart, stops` | 70 of 2815 | 2.5% |
| macOS 159 | `unexplained, links` | 58 of 2815 | 2.1% |

Every class of every reading is in [`bars.txt`](bars.txt) and [`causes.txt`](causes.txt).

## The pages, and how they were taken

160 candidates, 32 in each of five categories, no two on one host, none seen before ([`candidates.json`](candidates.json)).

| dropped | candidates |
|---|---|
| not resolved from two fleet boxes (an answer of 400 or more counts as none) | 38 |
| differs between the two boxes | 3 |
| redirects to another host or another page | 16 |
| not opened | 6 |
| fewer than 10 tab stops or no text field | 40 |
| passed, and over its category's quota of 8 | 19 |
| of the 38 selected: the copy failed the gate | 9 |
| of the 38 selected: needs a login | 0 |
| **the exam's pages** | **29** (app-like 9, gov 8, education 6, commerce 5, news 1) |

5 selected pages are kept under another final address of the same page. **The selection is short of news pages (1) and of pages with tables.** Each drop's reason is in [`held-out-pages.json`](held-out-pages.json).
No page was dropped after the capture. The new `browser error page` rule, run over A11-641's records, drops `space.com` and no other page.

## Frozen, run, and changed after

* [`freeze.json`](freeze.json): commit `841f486`, named 2026-12-16T17:48:09Z, before the fleet job was submitted (17:48:10Z).
* **Fleet:** job `fj-20261216T174810Z-04a150`, 29 pages × 2 passes on 10 boxes, 58 of 58 captured ([`boxes.md`](boxes.md), [`fleet-job.json`](fleet-job.json)).
* **Linux readings:** 17:48:26Z to 18:34:44Z, one at a time, 4 workers, all six in the rule's order, beside the fleet capture for the first 33 minutes. None was skipped or read twice.
* **macOS:** run 49871098269, 2 builds × 2 shards, 18:23Z to 18:36Z, every job got a runner ([`macos-run.txt`](macos-run.txt)).
* **Changed after the freeze**, nothing in the runtime, the package's source or the measure as read: `production_exam.py` (`figures.json`'s note called the pages the development ones; it now says what they are), and `src/supported.ts`,
  whose check of the version list refused an exam kept as an earlier round (its number is 4.5). Neither is read by a figure. The `src/` change is allowed by the
  [ticket's Decisions entry](https://linear.app/a11ign/issue/A11-642/featmiddleware-production-exam-2-foresay-on-30-new-fresh-pages-after) "Decisions (Owner (Claude, delegated by the chairman), 2026-12-16)".
* The unit-by-unit verdicts used the fleet's captures and a Tab walk of each untouched copy in Chromium 160, headless, 1008x729, made after the figures. It changes none of them.

## Each page

Linux and macOS, each side and build; the old walk was read on the frozen copies only.

| page | frozen 160 | frozen 159 | old walk 160 | old walk 159 | live 160 | live 159 | macOS 160 | macOS 159 |
|---|---|---|---|---|---|---|---|---|
| https://www.liverpool.gov.uk/ | 99.7% (326 of 327) | 99.7% (326 of 327) | 99.7% (326 of 327) | 99.7% (326 of 327) | not compared | not compared | not compared | not compared |
| https://www.wa.gov.au/ | 100.0% (121 of 121) | 100.0% (121 of 121) | 99.2% (120 of 121) | 100.0% (121 of 121) | 100.0% (121 of 121) | 100.0% (121 of 121) | 100.0% (121 of 121) | 100.0% (121 of 121) |
| https://www.alberta.ca/ | 100.0% (91 of 91) | 100.0% (91 of 91) | 100.0% (91 of 91) | 98.9% (90 of 91) | 100.0% (91 of 91) | 100.0% (91 of 91) | 98.9% (90 of 91) | 98.9% (90 of 91) |
| https://wa.gov/ | 97.9% (94 of 96) | 97.9% (94 of 96) | 97.9% (94 of 96) | 97.9% (94 of 96) | 97.9% (94 of 96) | 97.9% (94 of 96) | 97.9% (94 of 96) | 97.9% (94 of 96) |
| https://www.leeds.gov.uk/ | 95.5% (127 of 133) | 95.5% (127 of 133) | 94.7% (126 of 133) | 94.7% (126 of 133) | 95.5% (127 of 133) | 95.5% (127 of 133) | 95.5% (127 of 133) | 94.7% (126 of 133) |
| https://sam.gov/ | 94.3% (164 of 174) | 94.3% (164 of 174) | 50.6% (88 of 174) | 50.6% (88 of 174) | 89.1% (155 of 174) | 89.1% (155 of 174) | 89.1% (155 of 174) | 89.1% (155 of 174) |
| https://www.qld.gov.au/ | 91.7% (100 of 109) | 91.7% (100 of 109) | 91.7% (100 of 109) | 91.7% (100 of 109) | 91.7% (100 of 109) | 91.7% (100 of 109) | 91.7% (100 of 109) | 89.9% (98 of 109) |
| https://www.texas.gov/ | 99.2% (126 of 127) | 100.0% (127 of 127) | 100.0% (127 of 127) | 100.0% (127 of 127) | 100.0% (127 of 127) | 99.2% (126 of 127) | 100.0% (127 of 127) | 99.2% (126 of 127) |
| https://www.abdn.ac.uk/ | 96.8% (269 of 278) | 96.8% (269 of 278) | 96.8% (269 of 278) | 96.8% (269 of 278) | not compared | not compared | not compared | not compared |
| https://illinois.edu/ | not compared | not compared | not compared | not compared | not compared | not compared | not compared | not compared |
| https://www.brookes.ac.uk/ | 96.7% (29 of 30) | 96.7% (29 of 30) | 96.7% (29 of 30) | 96.7% (29 of 30) | 80.0% (24 of 30) | 76.7% (23 of 30) | 83.3% (25 of 30) | 76.7% (23 of 30) |
| https://www.lancaster.ac.uk/ | 95.0% (192 of 202) | 95.0% (192 of 202) | 95.0% (192 of 202) | 95.0% (192 of 202) | not compared | not compared | not compared | not compared |
| https://www.swansea.ac.uk/ | 98.8% (159 of 161) | 99.4% (160 of 161) | 99.4% (160 of 161) | 99.4% (160 of 161) | 99.4% (160 of 161) | 99.4% (160 of 161) | 98.1% (158 of 161) | 100.0% (161 of 161) |
| https://www.sussex.ac.uk/ | not compared | not compared | not compared | not compared | not compared | not compared | not compared | not compared |
| https://thepihut.com/ | 100.0% (17 of 17) | 94.1% (16 of 17) | 94.1% (16 of 17) | 94.1% (16 of 17) | 94.1% (16 of 17) | 94.1% (16 of 17) | 94.1% (16 of 17) | 100.0% (17 of 17) |
| https://www.cdw.com/ | 100.0% (171 of 171) | 100.0% (171 of 171) | 99.4% (170 of 171) | 98.8% (169 of 171) | 96.5% (165 of 171) | 96.5% (165 of 171) | 95.3% (163 of 171) | 98.8% (169 of 171) |
| https://www.woodcraft.com/ | 98.3% (294 of 299) | 99.3% (297 of 299) | 99.3% (297 of 299) | 99.3% (297 of 299) | 99.0% (296 of 299) | 99.0% (296 of 299) | 90.0% (269 of 299) | 99.0% (296 of 299) |
| https://www.cotswoldoutdoor.com/ | 55.6% (5 of 9) | 55.6% (5 of 9) | 55.6% (5 of 9) | 55.6% (5 of 9) | 100.0% (9 of 9) | 55.6% (5 of 9) | 55.6% (5 of 9) | 55.6% (5 of 9) |
| https://www.hobbycraft.co.uk/ | not compared | not compared | not compared | not compared | not compared | not compared | not compared | not compared |
| https://www.sfgate.com/ | 0.0% (0 of 158) | 0.0% (0 of 158) | 0.0% (0 of 158) | 0.0% (0 of 158) | 0.0% (0 of 158) | 0.0% (0 of 158) | 0.0% (0 of 158) | 0.0% (0 of 149) |
| https://superuser.com/ | not compared | not compared | not compared | not compared | not compared | not compared | 76.0% (136 of 179) | 75.4% (135 of 179) |
| https://rubygems.org/ | 96.3% (78 of 81) | 96.3% (78 of 81) | 92.6% (75 of 81) | 92.6% (75 of 81) | 93.8% (76 of 81) | 93.8% (76 of 81) | 91.4% (74 of 81) | 91.4% (74 of 81) |
| https://webaim.org/ | 100.0% (131 of 131) | 100.0% (131 of 131) | 100.0% (131 of 131) | 100.0% (131 of 131) | 100.0% (131 of 131) | 100.0% (131 of 131) | 100.0% (131 of 131) | 100.0% (131 of 131) |
| https://fonts.google.com/ | 89.2% (74 of 83) | 89.2% (74 of 83) | 91.6% (76 of 83) | 89.2% (74 of 83) | 78.3% (65 of 83) | 80.7% (67 of 83) | 73.5% (61 of 83) | 78.3% (65 of 83) |
| https://www.bing.com/ | 92.7% (165 of 178) | 91.6% (163 of 178) | 62.4% (111 of 178) | 61.2% (109 of 178) | 46.1% (82 of 178) | 42.1% (75 of 178) | 9.0% (16 of 178) | 23.2% (19 of 82) |
| https://validator.w3.org/ | 88.7% (94 of 106) | 87.7% (93 of 106) | 87.7% (93 of 106) | 87.7% (93 of 106) | 88.7% (94 of 106) | 87.7% (93 of 106) | 83.0% (88 of 106) | 84.0% (89 of 106) |
| https://crontab.guru/ | 94.4% (51 of 54) | 94.4% (51 of 54) | 94.4% (51 of 54) | 92.6% (50 of 54) | 94.4% (51 of 54) | 94.4% (51 of 54) | 94.4% (51 of 54) | 94.4% (51 of 54) |
| https://www.wikipedia.org/ | 15.9% (26 of 164) | 16.5% (27 of 164) | 15.9% (26 of 164) | 15.9% (26 of 164) | 14.6% (24 of 164) | 14.6% (24 of 164) | 14.6% (24 of 164) | 14.0% (23 of 164) |
| https://wise.com/ | 97.2% (241 of 248) | 97.2% (241 of 248) | 97.2% (241 of 248) | 97.2% (241 of 248) | 96.0% (238 of 248) | 96.0% (238 of 248) | 41.5% (103 of 248) | 41.5% (103 of 248) |
