# A11-759: a740-9 scored again with the current measure, and what is left

A development figure on SEEN pages (the frozen 1920x1080-steady round, 60 pages compared), never the production figure. No new reading and no fleet capture: the kept readings of A11-740's closing pass
(`readings/pass-a740-9`, read at `72080c1`, before #156 and #166) are scored with `main` at `6a9c780`, which holds the scorer's #160 (longest order-preserving matching), #162 (modal dialogs lined up) and #163 (a moved
stop is an `order` unit). Command: `dev_loop.sh <out> --primary-only --score-only readings/pass-a740-9 devtools-linux`, 19 s. Reports hold third parties' speech and stay on the host (ADR 0047): this note has counts,
classes, causes and page addresses only.

## Before and after

| build | a740-9 as scored then | the same readings, the current measure | units |
|---|---|---|---|
| 160.0.8195.19 | 97.5% (7479 of 7671) | 97.5% (7479 of 7671) | 7671 -> 7671 |
| 159.0.8154.6 | 97.7% (7493 of 7671) | 97.7% (7493 of 7671) | 7671 -> 7671 |

The figure and the unit total do not move, because #160 and #163 only move a miss from one class to another: a stop that moved was a miss before and is a miss of class `order` now, and the same 192 (160) and 178
(159) units miss. The classes that moved (units, 160 / 159):

| class | before | after |
|---|---|---|
| `order, stops` | 0 / 0 | 16 / 12 |
| `chromium build, stops` | 21 / 12 | 10 / 5 |
| `unexplained, stops` | 45 / 45 | 42 / 42 |
| `no counterpart, stops` | 14 / 14 | 13 / 13 |
| `no counterpart, formFields` | 13 / 18 | 10 / 15 |
| `chromium build, formFields` | 1 / 2 | 3 / 4 |

No class is over 1.5% on either build (both before and after); the largest is `unexplained, stops` at 42 units, 0.55% of 7671.

## What is left, by class (units, 160 / 159)

42 / 42 `unexplained, stops`; 16 / 12 `order, stops`; 14 / 14 `unexplained, landmarks`; 13 / 13 `no counterpart, stops`; 13 / 13 `unexplained, formFields`; 12 / 12 `no counterpart, landmarks`; 10 / 5 `chromium build, stops`;
10 / 15 `no counterpart, formFields`; 8 / 8 `unexplained, lists`; 6 / 6 `no counterpart, typed`; 6 / 0 `chromium build, typed`; 5 / 3 `unexplained, field`; 5 / 5 `unexplained, links`; 4 / 4 `unexplained, headings`;
3 / 2 `unexplained, frames`; 3 / 3 `no counterpart, headings`; 3 / 3 `chromium build, field`; 2 / 2 `no counterpart, stops` past the end of the walk (18111); 2 / 4 `chromium build, formFields`; 2 / 2 `unexplained, graphics`;
2 / 2 `history, headings` (18174); 1 each of `no counterpart, graphics` (18105), `unexplained, typed` (18106), `language, links` and `language, lists` (18106), `chromium build, landmarks` and `chromium build, lists`
(18117), `history, stops` (18146), `no counterpart, links` (18157), `no counterpart, field` (18181), `chromium build, field` (18182, 160 only). The rest are in `units/units.jsonl` of the out folder.

Pages with 3 units or more, 160: 18135 (23: 17 `unexplained, stops` and the facet and result rows), 18182 (the carousel's 8 `order` units, 4 `unexplained, formFields`, 6 `chromium build, typed`), 18145, 18103 (7 `no counterpart,
formFields`), 18174 (3 `unexplained, landmarks`, 4 `unexplained, lists`, 2 `history, headings`), 18144 (5 `no counterpart, landmarks`), 18117, 18146 (5 `unexplained, stops`), 18181 (6 `no counterpart, typed`), 18122,
18123, 18153, 18155, 18173.

## The stops classes, read raw (the top class)

`tab_stop_causes.py` over the steady round (`out/a759-rescore/scored/frozen-pages-1920x1080-steady`) names a cause for each of the 55 stops units of a build (110 over both builds, the two builds are identical in them).
The raw records were read for every page of the top class with 2 units or more: the fleet's capture (`middleware/results/frozen-pages-1920x1080-steady/`, both captures of a page) and Foresay's report of the page
(`readings/pass-a740-9/<build>/report.json`), stop by stop. A740's labels were checked, not copied:

| label | cause (per build) | units | pages and what the records show |
|---|---|---|---|
| page-state | results loaded later | 11 | 18135: the result cards are `article`, `N of 10` then `N of 20` in Foresay's trees, and `document ... N of 30` and an object character from the first card in the fleet's, in both of its captures: the page loads results as it is used, and the fleet's walk met the page with 30. Even with the role word said as the fleet says it, the set size would still differ |
| page-state | name cut by the page | 5 | 18135: the page itself cuts a facet's name with `...`, at another letter in the fleet's window than in Foresay's (the same prefix of one name) |
| page-state | content differs | 2 | 18113 (a different post's link), 18114 (a banner that rotates) |
| page-state | walk start | 4 | 18111, 18122, 18144, 18145: the fleet's walk starts on another control than the skip link Foresay starts with |
| Foresay-side | lost focus move | 19 | 15 pages with 1 to 3 units each: Foresay's own run lost the focus move (`passive-runs.json`'s lost events), so the unit is Foresay's by what the run did |
| Foresay-side | off screen on focus | 6 | 18146 (5: the fleet says `off screen`, Foresay does not) and 18117 (1): one tree's geometry against the other's |
| open | other | 8 | 18120, 18124 (a skip link at left -10000 that Foresay says `off screen` and the fleet does not: what the page does on focus in the fleet's browser is not established), 18122 (an empty word in the fleet's editor), 18134 (a cookie button predicted as an unnamed `section`), 18150 (an advertisement's frame), 18123 and 18131 (a reading of A11-738 only) |
| scorer | none found | 0 | no stop was found to agree and still be counted as a miss |

Foresay-side and open units of the two stops classes together: 19 + 6 + 8 = 33 per build, 0.43% of 7671. The 22 units labelled page-state are 0.29%.

The other classes were not read raw (`units/units.jsonl` of the out folder carries the text of each unit): they are counted as Foresay-side or open for the decision, an upper bound. Where they are:
`order, stops` (16 / 12): 18182 (8), 18145 (4), and 1 each on 18144, 18163, 18179 and 18181; the stop is on both sides and stands elsewhere in Foresay's walk. `chromium build, stops` (10 / 5): 18117, 18120, 18124, 18135,
18142 and 18146, where the two builds' trees differ (an `off screen` word, an unplayable video's grouping). A740's reading of 18182 as a carousel is not re-checked here.

## The decision

A Foresay-side class holds more than 0.5 points when its Foresay-side units are over 0.5% of the build's units on either build, 39 units of 7671. None does:

| class | Foresay-side or open (upper bound), 160 / 159 | share of 7671 |
|---|---|---|
| `unexplained, stops` and `no counterpart, stops` together (55 units a build, 22 of them page-state) | 33 / 33 | 0.43% |
| `order, stops` | 16 / 12 | 0.21% |
| `unexplained, landmarks` | 14 / 14 | 0.18% |
| every other class | at most 13 / 15 | at most 0.20% |

So there is no Foresay-side class over 0.5 points, and no fix is made: what is left of the stops classes is the fleet's page state (the feed that loads as it is used, the pages' own cut names, the rotating banners, the walk's
start) and a small residue of 33 units with no one cause (the largest cause is 19 lost focus moves on 15 pages, 1 to 3 units each, none a class of its own). The largest single cause that Foresay could still change is
`lost focus move`, 0.25%; A11-740's closing figure stands.

## A defect found on the path, fixed

`units.sh build` of this out folder stopped at `18108 stops 7 was scored with other words`: `build_units.py` placed a unit by the longest matching alone, and since #163 a stop that moved is scored against the stop
it moved to. `stop_places` places a moved stop (and a stop that stands where it stood) as `measure.stop_order` does, with a test (`test_build_units.py`, `test_a_moved_stop_stands_against_the_stop_it_moved_to`).
