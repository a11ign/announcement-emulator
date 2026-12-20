# A11-770, step 1: the page-by-page misses

Counts, ports and kinds only (ADR 0047). Source: the raw scored rows `out-<pass>/units/units.jsonl` of readings `a765-5a` and `a765-5b` (code of #176, exam 4 scored against `production-exam-4-a11-765`); a dev-loop reading has no `agreement.json`. A miss is an `in_figure` row with verdict `miss`: 763 over two readings x two builds (190.8 a reading-build) on 53 pages. One unit is about 0.01 point of the combined figure.

## Every page with a miss

The cause is the row's `class` (what the scorer's cause tool reads from the raw record), by units over the four reading-builds.

| port | set | 5a/160 | 5a/159 | 5b/160 | 5b/159 | total | classes |
|---|---|---|---|---|---|---|---|
| 18135 | dev | 19 | 16 | 20 | 20 | 75 | unexplained, stops 72; chromium build, stops 3 |
| 18117 | dev | 9 | 10 | 11 | 10 | 40 | unexplained, stops 10; no counterpart, landmarks 8; chromium build, stops 6; chromium build, field 4; chromium build, landmarks 4; chromium build, formFields 4; chromium build, lists 4 |
| 18146 | dev | 7 | 7 | 9 | 14 | 37 | chromium build, stops 20; unexplained, stops 10; history, stops 4; order, stops 3 |
| 18174 | dev | 9 | 9 | 9 | 9 | 36 | unexplained, lists 14; unexplained, landmarks 10; history, headings 8; chromium build, landmarks 2; chromium build, lists 2 |
| 18181 | dev | 9 | 9 | 9 | 9 | 36 | no counterpart, typed 24; order, stops 4; no counterpart, stops 4; no counterpart, field 4 |
| 18113 | dev | 10 | 10 | 3 | 10 | 33 | no counterpart, typed 12; chromium build, typed 6; unexplained, stops 4; unexplained, landmarks 4; unexplained, links 4; no counterpart, field 2; chromium build, field 1 |
| 18103 | dev | 8 | 7 | 8 | 7 | 30 | unexplained, formFields 24; unexplained, landmarks 4; unexplained, frames 2 |
| 18144 | dev | 7 | 7 | 7 | 7 | 28 | no counterpart, landmarks 20; unexplained, stops 4; unexplained, landmarks 4 |
| 18182 | dev | 7 | 8 | 7 | 6 | 28 | unexplained, formFields 16; unexplained, stops 4; unexplained, landmarks 4; chromium build, stops 2; order, stops 2 |
| 18153 | dev | 6 | 7 | 7 | 7 | 27 | unexplained, formFields 12; unexplained, headings 4; unexplained, links 4; unexplained, lists 4; unexplained, field 2; chromium build, field 1 |
| 18501 | exam 4 | 6 | 6 | 7 | 6 | 25 | unexplained, stops 13; unexplained, formFields 8; order, stops 3; unexplained, field 1 |
| 18122 | dev | 8 | 6 | 3 | 4 | 21 | unexplained, stops 8; unexplained, field 4; no counterpart, formFields 4; chromium build, formFields 3; chromium build, graphics 2 |
| 18514 | exam 4 | 5 | 5 | 5 | 5 | 20 | no counterpart, graphics 12; unexplained, landmarks 8 |
| 18106 | dev | 4 | 4 | 5 | 6 | 19 | language, links 8; language, lists 8; unexplained, field 2; unexplained, typed 1 |
| 18124 | dev | 4 | 3 | 7 | 3 | 17 | unexplained, stops 8; chromium build, stops 6; chromium build, links 2; chromium build, graphics 1 |
| 18155 | dev | 4 | 4 | 4 | 4 | 16 | unexplained, formFields 8; unexplained, headings 4; unexplained, frames 4 |
| 18513 | exam 4 | 4 | 5 | 4 | 3 | 16 | unexplained, stops 10; unexplained, headings 4; chromium build, stops 2 |
| 18515 | exam 4 | 4 | 4 | 4 | 4 | 16 | unexplained, formFields 8; unexplained, stops 4; unexplained, links 4 |
| 18536 | exam 4 | 4 | 4 | 4 | 4 | 16 | unexplained, stops 12; unexplained, links 4 |
| 18118 | dev | 1 | 0 | 7 | 7 | 15 | no counterpart, typed 12; no counterpart, field 2; chromium build, field 1 |
| 18145 | dev | 3 | 4 | 4 | 4 | 15 | unexplained, stops 6; order, stops 4; unexplained, field 4; chromium build, stops 1 |
| 18123 | dev | 3 | 4 | 4 | 3 | 14 | unexplained, stops 4; no counterpart, stops 4; unexplained, formFields 4; chromium build, stops 2 |
| 18150 | dev | 3 | 4 | 3 | 3 | 13 | unexplained, stops 2; unexplained, landmarks 2; unexplained, frames 2; chromium build, stops 2; chromium build, landmarks 2; chromium build, frames 2; chromium build, field 1 |
| 18111 | dev | 1 | 1 | 5 | 5 | 12 | unexplained, formFields 8; unexplained, stops 4 |
| 18120 | dev | 4 | 3 | 3 | 2 | 12 | unexplained, stops 6; chromium build, stops 6 |
| 18128 | dev | 3 | 3 | 3 | 3 | 12 | no counterpart, landmarks 8; unexplained, landmarks 4 |
| 18157 | dev | 3 | 3 | 3 | 3 | 12 | no counterpart, formFields 4; no counterpart, links 4; unexplained, links 4 |
| 18519 | exam 4 | 3 | 3 | 3 | 3 | 12 | no counterpart, stops 4; no counterpart, formFields 4; unexplained, formFields 4 |
| 18176 | dev | 6 | 1 | 1 | 2 | 10 | chromium build, stops 4; unexplained, formFields 4; chromium build, landmarks 2 |
| 18105 | dev | 2 | 2 | 2 | 2 | 8 | unexplained, landmarks 4; no counterpart, graphics 4 |
| 18112 | dev | 2 | 2 | 2 | 2 | 8 | no counterpart, headings 8 |
| 18114 | dev | 2 | 2 | 1 | 2 | 7 | unexplained, stops 6; chromium build, stops 1 |
| 18131 | dev | 2 | 2 | 2 | 1 | 7 | order, stops 7 |
| 18539 | exam 4 | 2 | 1 | 1 | 2 | 6 | unexplained, formFields 4; chromium build, stops 2 |
| 18102 | dev | 1 | 1 | 1 | 1 | 4 | unexplained, lists 4 |
| 18134 | dev | 1 | 1 | 1 | 1 | 4 | unexplained, stops 4 |
| 18140 | dev | 1 | 1 | 1 | 1 | 4 | unexplained, headings 4 |
| 18141 | dev | 1 | 1 | 1 | 1 | 4 | unexplained, landmarks 4 |
| 18142 | dev | 1 | 1 | 1 | 1 | 4 | no counterpart, stops 4 |
| 18163 | dev | 1 | 1 | 1 | 1 | 4 | unexplained, stops 4 |
| 18170 | dev | 1 | 1 | 1 | 1 | 4 | unexplained, landmarks 4 |
| 18173 | dev | 1 | 1 | 1 | 1 | 4 | no counterpart, landmarks 4 |
| 18504 | exam 4 | 1 | 1 | 1 | 1 | 4 | chromium build, landmarks 4 |
| 18512 | exam 4 | 1 | 1 | 1 | 1 | 4 | unexplained, headings 4 |
| 18516 | exam 4 | 1 | 1 | 1 | 1 | 4 | unexplained, landmarks 4 |
| 18521 | exam 4 | 1 | 1 | 1 | 1 | 4 | unexplained, landmarks 4 |
| 18522 | exam 4 | 1 | 1 | 1 | 1 | 4 | unexplained, landmarks 4 |
| 18540 | exam 4 | 1 | 1 | 1 | 1 | 4 | no counterpart, landmarks 4 |
| 18110 | dev | 1 | 0 | 1 | 1 | 3 | unexplained, field 2; chromium build, field 1 |
| 18158 | dev | 1 | 0 | 1 | 0 | 2 | chromium build, field 2 |
| 18179 | dev | 0 | 0 | 1 | 0 | 1 | chromium build, field 1 |
| 18507 | exam 4 | 0 | 0 | 1 | 0 | 1 | unexplained, field 1 |
| 18509 | exam 4 | 1 | 0 | 0 | 0 | 1 | unexplained, field 1 |

## The same misses by class, with every page that holds them

| class | units a reading-build | pages (units over the four) |
|---|---|---|
| unexplained, stops | 48.8 | 18135 (72), 18501 (13), 18536 (12), 18117 (10), 18146 (10), 18513 (10), 18122 (8), 18124 (8), 18114 (6), 18120 (6), 18145 (6), 18111 (4), 18113 (4), 18123 (4), 18134 (4), 18144 (4), 18163 (4), 18182 (4), 18515 (4), 18150 (2) |
| unexplained, formFields | 25.0 | 18103 (24), 18182 (16), 18153 (12), 18155 (8), 18515 (8), 18501 (8), 18111 (8), 18123 (4), 18176 (4), 18519 (4), 18539 (4) |
| unexplained, landmarks | 16.0 | 18174 (10), 18514 (8), 18103 (4), 18105 (4), 18113 (4), 18128 (4), 18141 (4), 18144 (4), 18170 (4), 18182 (4), 18522 (4), 18516 (4), 18521 (4), 18150 (2) |
| chromium build, stops | 14.2 | 18146 (20), 18117 (6), 18120 (6), 18124 (6), 18176 (4), 18135 (3), 18182 (2), 18123 (2), 18539 (2), 18513 (2), 18150 (2), 18145 (1), 18114 (1) |
| no counterpart, typed | 12.0 | 18181 (24), 18113 (12), 18118 (12) |
| no counterpart, landmarks | 11.0 | 18144 (20), 18117 (8), 18128 (8), 18173 (4), 18540 (4) |
| order, stops | 5.8 | 18131 (7), 18145 (4), 18181 (4), 18501 (3), 18146 (3), 18182 (2) |
| unexplained, lists | 5.5 | 18174 (14), 18102 (4), 18153 (4) |
| unexplained, links | 5.0 | 18113 (4), 18153 (4), 18157 (4), 18515 (4), 18536 (4) |
| unexplained, headings | 5.0 | 18140 (4), 18153 (4), 18155 (4), 18512 (4), 18513 (4) |
| unexplained, field | 4.2 | 18122 (4), 18145 (4), 18106 (2), 18110 (2), 18153 (2), 18509 (1), 18507 (1), 18501 (1) |
| no counterpart, graphics | 4.0 | 18514 (12), 18105 (4) |
| no counterpart, stops | 4.0 | 18123 (4), 18142 (4), 18181 (4), 18519 (4) |
| chromium build, landmarks | 3.5 | 18117 (4), 18504 (4), 18176 (2), 18150 (2), 18174 (2) |
| chromium build, field | 3.0 | 18117 (4), 18158 (2), 18110 (1), 18118 (1), 18150 (1), 18153 (1), 18179 (1), 18113 (1) |
| no counterpart, formFields | 3.0 | 18122 (4), 18157 (4), 18519 (4) |
| unexplained, frames | 2.0 | 18155 (4), 18103 (2), 18150 (2) |
| language, links | 2.0 | 18106 (8) |
| language, lists | 2.0 | 18106 (8) |
| no counterpart, headings | 2.0 | 18112 (8) |
| no counterpart, field | 2.0 | 18181 (4), 18113 (2), 18118 (2) |
| history, headings | 2.0 | 18174 (8) |
| chromium build, formFields | 1.8 | 18117 (4), 18122 (3) |
| chromium build, lists | 1.5 | 18117 (4), 18174 (2) |
| chromium build, typed | 1.5 | 18113 (6) |
| history, stops | 1.0 | 18146 (4) |
| no counterpart, links | 1.0 | 18157 (4) |
| chromium build, graphics | 0.8 | 18122 (2), 18124 (1) |
| chromium build, links | 0.5 | 18124 (2) |
| chromium build, frames | 0.5 | 18150 (2) |
| unexplained, typed | 0.2 | 18106 (1) |

## `off screen` (A11-765 step 5), every unit

Definition: a miss whose Foresay and fleet texts differ in the `off screen` word (`foresay_says_off_screen` != `fleet_says_off_screen`). 106 units over the four (26.5 a reading-build): the fleet says it and Foresay does not 52 (13.0), Foresay says it and the fleet does not 54 (13.5). This matches the plan's 26.5 a reading-build (13.0 and 13.5). A unit with no geometry is a unit of another kind (a landmark, a field probe) whose text carries the word.

Units with geometry (build 160, reading 5a; the 159 build and 5b hold the same stops within a unit or two), `i` the unit's index, box and viewport in px:

| port | i | who says it | before top/height/off | after top/off | viewport h | scroll dy | stays off | reading |
|---|---|---|---|---|---|---|---|---|
| 18117 | 0 | fleet | -1/1/False | -1/False | 1041 | 0 | False | fleet says it, Foresay's box is inside the viewport |
| 18117 | 3 | fleet | -42/27/True | -42/True | 1041 | 0 | False | Foresay's box flagged off screen but its text omits it |
| 18120 | 6 | Foresay | 192/18/True | 192/True | 1041 | 0 | True | box above/at the viewport edge or of no height |
| 18120 | 23 | Foresay | 779/0/True | 645/True | 1041 | 2094 | True | box above/at the viewport edge or of no height |
| 18123 | 67 | Foresay | 368/24/True | 368/True | 1041 | 0 | True | box above/at the viewport edge or of no height |
| 18124 | 6 | Foresay | 192/18/True | 192/True | 1041 | 0 | True | box above/at the viewport edge or of no height |
| 18124 | 23 | Foresay | 779/0/True | 645/True | 1041 | 0 | True | box above/at the viewport edge or of no height |
| 18135 | 49 | Foresay | 1047/43/True | 1047/True | 1041 | 0 | True | box below the viewport, no scroll: Foresay says it, fleet does not |
| 18135 | 50 | Foresay | 1203/14/True | 1203/True | 1041 | 0 | True | box below the viewport, no scroll: Foresay says it, fleet does not |
| 18135 | 51 | Foresay | 1229/14/True | 1229/True | 1041 | 0 | True | box below the viewport, no scroll: Foresay says it, fleet does not |
| 18144 | 0 | Foresay | -7/6/True | -7/True | 1041 | 0 | True | box above/at the viewport edge or of no height |
| 18145 | 1 | fleet | 97/92/False | -131/True | 1041 | 0 | False | fleet says it, Foresay's box is inside the viewport |
| 18146 | 2 | fleet | 305/40/True | 305/True | 1041 | 0 | False | Foresay's box flagged off screen but its text omits it |
| 18146 | 3 | fleet | 347/40/True | 347/True | 1041 | 0 | False | Foresay's box flagged off screen but its text omits it |
| 18146 | 4 | fleet | 388/40/True | 388/True | 1041 | 0 | False | Foresay's box flagged off screen but its text omits it |
| 18146 | 5 | fleet | 429/40/True | 429/True | 1041 | 0 | False | Foresay's box flagged off screen but its text omits it |
| 18146 | 6 | fleet | 470/40/True | 470/True | 1041 | 0 | False | Foresay's box flagged off screen but its text omits it |
| 18146 | 7 | fleet | 511/40/True | 511/True | 1041 | 0 | False | Foresay's box flagged off screen but its text omits it |
| 18163 | 82 | Foresay | 3942/0/True | 0/True | 1041 | -3942 | True | box below the viewport, no scroll: Foresay says it, fleet does not |
| 18513 | 65 | Foresay | 2858/0/True | 2858/True | 1041 | 0 | True | box below the viewport, no scroll: Foresay says it, fleet does not |
| 18513 | 98 | Foresay | 3819/0/True | 3819/True | 1041 | 2038 | True | box below the viewport, no scroll: Foresay says it, fleet does not |
| 18539 | 18 | fleet | 403/33/True | 1205/True | 1041 | 802 | False | Foresay's box flagged off screen but its text omits it |

Units with no geometry (not stops), by port and who says the word, units over the four: 18117 fleet (4), 18145 fleet (4).

Reading: Foresay says it with a box below the viewport and no scroll (18135 tops 1047-1229 against 1041; 18120, 18124, 18513 boxes of height 0-18); the fleet says it where Foresay's box is inside the viewport (18146 tops 305-511, 18145). The rows hold no scroll-on-focus measurement, so no single rule decides one direction; no code is written (the plan's "if no single rule decides them, no code"). The earlier `off screen` rules the keep rule dropped (dev-loop passes 4, 7, 12, 13, 16, 21) were geometry guesses too; none is tried again here.

## Fleet page state

### Units whose fleet passes differ (`fleet-differs`, outside the figure)

232 units over the four, 58 a reading-build.

| port | units over the four |
|---|---|
| 18509 | 64 |
| 18135 | 28 |
| 18155 | 24 |
| 18145 | 20 |
| 18535 | 16 |
| 18516 | 8 |
| 18519 | 8 |
| 18101 | 4 |
| 18102 | 4 |
| 18103 | 4 |
| 18104 | 4 |
| 18105 | 4 |
| 18106 | 4 |
| 18108 | 4 |
| 18109 | 4 |
| 18114 | 4 |
| 18130 | 4 |
| 18164 | 4 |
| 18501 | 4 |
| 18507 | 4 |
| 18515 | 4 |
| 18522 | 4 |
| 18536 | 4 |

### Misses that are the fleet browser's or the page's own state

* `history` (the fleet's browser has visited links): 18174 (8), 18146 (4) = 12 units over the four.
* 18519: the fleet's two passes differ by a button or two (A11-765 step 1 note); its misses: 12 units over the four.
* 18135 feed items: the fleet counts 30 articles, Foresay 20, with `aria-setsize` -1 in the page (read from the snapshot's script, not from the fleet's record): named as page state, not yet confirmed from a raw fleet record.
* 18120: the player modal is A11-769's; its units (12 over the four) are listed here and not requested.

These go to the fleet ticket through `writer-request.json` (one request holding all the ports above).

## Order for the next fixes (the table wins over the plan)

1. 18135 feed items and truncated check-box labels.
2. Landmarks (no counterpart / `navigation landmark` / unexplained): 18144, 18117, 18174, 18514.
3. `unexplained, formFields`: 18103, 18182, 18153, 18155, 18515, 18501.
4. The field probe with no counterpart: 18181, 18113, 18118.

## What this PR does not do

No Foresay code changed and no reading taken: each fix needs a raw read of both fleet passes and a replay. Step 1 of the plan, table only.
