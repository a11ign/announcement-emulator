# A11-770, step 1: the page-by-page misses

Counts, ports and kinds only (ADR 0047). Source: the raw scored rows `out-<pass>/units/units.jsonl` of readings `a765-5a` and `a765-5b` (code of #176, exam 4 scored against `production-exam-4-a11-765`); a dev-loop reading has no `agreement.json`. `in_figure` rows with verdict `miss`: 763 over the two readings and two builds (mean 190.8 a reading-build). One unit is about 0.01 point of the combined figure.

## Pages holding most misses (top 25)

| port | set | 5a/160 | 5a/159 | 5b/160 | 5b/159 | total | classes (units over the four) |
|---|---|---|---|---|---|---|---|
| 18135 | dev | 19 | 16 | 20 | 20 | 75 | unexplained, stops 72; chromium build, stops 3 |
| 18117 | dev | 9 | 10 | 11 | 10 | 40 | unexplained, stops 10; no counterpart, landmarks 8; chromium build, stops 6 |
| 18146 | dev | 7 | 7 | 9 | 14 | 37 | chromium build, stops 20; unexplained, stops 10; history, stops 4 |
| 18174 | dev | 9 | 9 | 9 | 9 | 36 | unexplained, lists 14; unexplained, landmarks 10; history, headings 8 |
| 18181 | dev | 9 | 9 | 9 | 9 | 36 | no counterpart, typed 24; order, stops 4; no counterpart, stops 4 |
| 18113 | dev | 10 | 10 | 3 | 10 | 33 | no counterpart, typed 12; chromium build, typed 6; unexplained, stops 4 |
| 18103 | dev | 8 | 7 | 8 | 7 | 30 | unexplained, formFields 24; unexplained, landmarks 4; unexplained, frames 2 |
| 18144 | dev | 7 | 7 | 7 | 7 | 28 | no counterpart, landmarks 20; unexplained, stops 4; unexplained, landmarks 4 |
| 18182 | dev | 7 | 8 | 7 | 6 | 28 | unexplained, formFields 16; unexplained, stops 4; unexplained, landmarks 4 |
| 18153 | dev | 6 | 7 | 7 | 7 | 27 | unexplained, formFields 12; unexplained, headings 4; unexplained, links 4 |
| 18501 | exam 4 | 6 | 6 | 7 | 6 | 25 | unexplained, stops 13; unexplained, formFields 8; order, stops 3 |
| 18122 | dev | 8 | 6 | 3 | 4 | 21 | unexplained, stops 8; unexplained, field 4; no counterpart, formFields 4 |
| 18514 | exam 4 | 5 | 5 | 5 | 5 | 20 | no counterpart, graphics 12; unexplained, landmarks 8 |
| 18106 | dev | 4 | 4 | 5 | 6 | 19 | language, links 8; language, lists 8; unexplained, field 2 |
| 18124 | dev | 4 | 3 | 7 | 3 | 17 | unexplained, stops 8; chromium build, stops 6; chromium build, links 2 |
| 18155 | dev | 4 | 4 | 4 | 4 | 16 | unexplained, formFields 8; unexplained, headings 4; unexplained, frames 4 |
| 18515 | exam 4 | 4 | 4 | 4 | 4 | 16 | unexplained, formFields 8; unexplained, stops 4; unexplained, links 4 |
| 18536 | exam 4 | 4 | 4 | 4 | 4 | 16 | unexplained, stops 12; unexplained, links 4 |
| 18513 | exam 4 | 4 | 5 | 4 | 3 | 16 | unexplained, stops 10; unexplained, headings 4; chromium build, stops 2 |
| 18118 | dev | 1 | 0 | 7 | 7 | 15 | no counterpart, typed 12; no counterpart, field 2; chromium build, field 1 |
| 18145 | dev | 3 | 4 | 4 | 4 | 15 | unexplained, stops 6; order, stops 4; unexplained, field 4 |
| 18123 | dev | 3 | 4 | 4 | 3 | 14 | unexplained, stops 4; no counterpart, stops 4; unexplained, formFields 4 |
| 18150 | dev | 3 | 4 | 3 | 3 | 13 | unexplained, stops 2; unexplained, landmarks 2; unexplained, frames 2 |
| 18111 | dev | 1 | 1 | 5 | 5 | 12 | unexplained, formFields 8; unexplained, stops 4 |
| 18120 | dev | 4 | 3 | 3 | 2 | 12 | unexplained, stops 6; chromium build, stops 6 |

## The same misses by class, with the pages that hold them

| class | units a reading-build (mean of 4) | pages (units over the four) |
|---|---|---|
| unexplained, stops | 48.8 | 18135 (72), 18501 (13), 18536 (12), 18117 (10), 18146 (10), 18513 (10) |
| unexplained, formFields | 25.0 | 18103 (24), 18182 (16), 18153 (12), 18155 (8), 18515 (8), 18501 (8) |
| unexplained, landmarks | 16.0 | 18174 (10), 18514 (8), 18103 (4), 18105 (4), 18113 (4), 18128 (4) |
| chromium build, stops | 14.2 | 18146 (20), 18117 (6), 18120 (6), 18124 (6), 18176 (4), 18135 (3) |
| no counterpart, typed | 12.0 | 18181 (24), 18113 (12), 18118 (12) |
| no counterpart, landmarks | 11.0 | 18144 (20), 18117 (8), 18128 (8), 18173 (4), 18540 (4) |
| order, stops | 5.8 | 18131 (7), 18145 (4), 18181 (4), 18501 (3), 18146 (3), 18182 (2) |
| unexplained, lists | 5.5 | 18174 (14), 18102 (4), 18153 (4) |
| unexplained, links | 5.0 | 18113 (4), 18153 (4), 18157 (4), 18515 (4), 18536 (4) |
| unexplained, headings | 5.0 | 18140 (4), 18153 (4), 18155 (4), 18512 (4), 18513 (4) |
| unexplained, field | 4.2 | 18122 (4), 18145 (4), 18106 (2), 18110 (2), 18153 (2), 18509 (1) |
| no counterpart, graphics | 4.0 | 18514 (12), 18105 (4) |
| no counterpart, stops | 4.0 | 18123 (4), 18142 (4), 18181 (4), 18519 (4) |
| chromium build, landmarks | 3.5 | 18117 (4), 18504 (4), 18176 (2), 18150 (2), 18174 (2) |
| chromium build, field | 3.0 | 18117 (4), 18158 (2), 18110 (1), 18118 (1), 18150 (1), 18153 (1) |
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

## `off screen` (A11-765 step 5)

280 units over the four (70.0 a reading-build): the fleet says it and Foresay does not on 52, Foresay says it and the fleet does not on 54. Read from the rows at the focus event (box, viewport, `scroll_dy`, `stays_off_screen`):

* Foresay adds it with the box below the viewport and no scroll (18135: top 1047/1203/1229 against a viewport of 1041, `scroll_dy` 0; 18120 and 18124: a box of height 0 or 18 at top 192/645/779 flagged off screen; 18513: height 0). The fleet does not say it for the same stops, so either the fleet scrolled the focus into view or its viewport is taller: that is a rule about the scroll-on-focus step, and the rows alone do not decide it.
* The fleet adds it with Foresay's box inside the viewport (18146: tops 305-511, height 40, `before_offscreen` true in the row but Foresay's speech says nothing; 18145: a box that moves to -131 after the focus). The two readings of the box disagree inside one row, which no one rule in `off_screen` explains.
* Many rows carry no geometry at all (a landmark, a field probe, a `typed` unit): they are not stops, and are the other classes' units.
* Result: no single rule decides one direction without a scroll-on-focus measurement the rows do not hold. No code change is made for it in this step (the plan's "if no single rule decides them, no code"). The earlier `off screen` rules the keep rule dropped (dev-loop passes 4, 7, 12, 13, 16, 21) were also geometry guesses; this step tries none.

## Fleet page state (the fleet's own two passes differ, or the page's own state)

* `fleet-differs` rows (outside the figure): 232 over the four, on 23 pages; most: 18509 (64), 18135 (28), 18155 (24), 18145 (20), 18535 (16), 18516 (8), 18519 (8), 18101 (4).
* 18519: the fleet's two passes differ by a button or two (A11-765 step 1). 18174 and 18146: `history` units (the fleet's browser has visited links): 12 units.
* 18135's feed: the fleet counts 30 articles where Foresay's page holds 20 (`aria-setsize` is -1 in the page, so the count is each side's own); read as page state until a raw record shows otherwise.

## Order for the next fixes (the table wins over the plan)

1. 18135 feed items and truncated check-box labels (75 units over the four, the largest page): the role is `document` for the fleet and `article` for Foresay, set size 30 against 20.
2. Landmarks (no counterpart / `navigation landmark` / unexplained): 18144, 18117, 18174, 18514.
3. `unexplained, formFields`: 18103, 18182, 18153, 18155, 18515, 18501.
4. The field probe with no counterpart: 18181, 18113, 18118.

## What this PR does not do

No Foresay code changed and no reading taken: each fix above needs a raw read of both fleet passes and a replay, and no one rule was found in the rows alone. This is step 1 of the plan, table only.
