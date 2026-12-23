# A11-865, step 2 of 4: the corpus walk reads a page in the state the fleet read it

Every figure here is a development figure on seen pages, never the production figure, and fills no evidence field (ADR 0047). Counts, ports and causes only.

## What changed

`sample-suite/tests/corpus/as-captured.ts`, called after the page is opened and before the scroll pass: the worker's calming style and animation pause, then one Escape dispatched inside the page, none while a modal dialog is open. The corpus, large and structure walks call it.

## Before and after

`dev_loop.sh --only` on 14 pages and 6 guard pages, both builds. BEFORE is the branch's base (main 43977d9). Scored with `only_pages.py`. Misses per page are the mean of the reads; `reads` is per side.

| port | reads | 160 | 159 |
|---|---|---|---|
| 18653 | 3 | 27.7 -> 27.7 | 29.0 -> 28.3 |
| 18633 | 3 | 12.3 -> 11.3 | 14.0 -> 13.0 |
| 18709 | 1 | 30 -> 30 | 30 -> 30 |
| 18527 | 1 | 27 -> 0 | 31 -> 1 |
| 18521 | 1 | 24 -> 2 | 24 -> 2 |
| 18107 | 1 | 26 -> 15 | 18 -> 7 |
| 18135 | 3 | 23.3 -> 23.0 | 22.3 -> **23.7** |
| 18180 | 3 | 12.7 -> **14.0** | 14.0 -> 13.7 |
| 18511 | 3 | 15.7 -> 14.3 | 15.3 -> **16.0** |
| 18689 | 3 | 11.7 -> **17.0** | 11.3 -> **15.0** |
| 18116 | 3 | 33.7 -> 29.7 | 30.0 -> 27.0 |
| 18115 | 3 | 7.3 -> 6.7 | 6.3 -> **7.7** |
| 18108 | 1 | 3 -> 2 | 6 -> 2 |
| 18146 | 1 | 7 -> 6 | 14 -> 6 |
| **14 pages** | | **261.4 -> 198.7** | **265.2 -> 192.4** |

The 14 pages hold 3463 units in each build: 13% of the figure's units in `owner-1` (26229 on 160, 26253 on 159). Of these pages' units, 92.5% -> 94.3% agree on 160 and 92.3% -> 94.4% on 159. **The whole set's figure and share are not measured here.** The Owner's pass gives them.

Guard pages (one read a side): no page has more misses. 18113 went from 7 to 0 on 160; the others did not move.

`owner-1` (main 7c3abf5, before A11-866) had, on 160 / 159: 18653 37/34, 18633 35/35, 18709 30/30, 18527 28/28, 18521 24/24, 18107 18/28 (159 / 160), 18135 22/22, 18180 22/22.

18527: the 26 missed links are gone on both builds, so the load's sweep has the tree after the Escape.

## The pages that read worse

| port | units | cause |
|---|---|---|
| 18689 | 6 link stops gain `off screen` | **the calming.** With the calming alone they appear; with the Escape alone they mostly do not. Calming after the scroll pass does not remove them all |
| 18180 | the first menu link reads `collapsed`, and on 160 the first stop differs | **the calming**, in the same way. Calming after the scroll pass does not remove them |
| 18135 | one footer link gains `off screen` (159) | not isolated: neither step alone showed it in 4 reads, and it was missed before in 4 of 6 reads |
| 18115 | two footer links: the fleet says `off screen`, Foresay does not (159) | not isolated |
| 18511 | a volume slider says another value (159) | not isolated |

The fleet calms its page too. On pages opened with no Foresay, none of the two steps changed which Tab stops of 18689, 18180 and 18135 are off the screen or `expanded`. So the difference left on 18689 and 18180 is in what Foresay reads of a calmed page. **Why is not established.** It is for step 4, which works in the runtime.

## Reading time

About 31 minutes of reading in all, under the plan's 45.

## Not the same as the worker

* The worker holds its Escape for the dialog the capture began in only where the focus does not type into the page. With the focus in a field it presses it. The walk holds it for any open modal, as the plan says.
* The worker calms after the page has settled and calms again before its Tab walk. The walk calms once, after the load.
* A dispatched event makes no browser default action: a `popover="auto"` open at load stays open.

## Base

A11-875, A11-871 and A11-876 merged after these reads and were not read with this change. A11-875 changes the walk's pace and can move 18107.
