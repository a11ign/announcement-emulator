# A11-971, step 3: a scroll alone lists nothing again, and the closing note (2026-12-26)

Readings: `dev_loop.sh --only ...` on both builds against pass `owner-9` (6f73d3ed). These are the pages named, not the figure.

## The regression of step 2 (18631, 18689): repaired

The walk scrolls to the box's place once the lists are read. On these two pages the header drops its menu when scrolled, and the predictor swept the load again from that tree. Two ways, both races:

1. **The load was already quiet (18631).** At the first Tab the page was back at its top with the header not yet drawn again, and that tree read as late content.
2. **The load was not yet quiet (18689).** Tree reads of about 1 s: the walk scrolled first, and the scrolled tree became the one swept.

The rule (`predict.py`, `scrolled_on`, `taken_by_the_scroll`, `not_yet_back`): a tree scrolled further down that has lost something does not take the place of the load's tree; a tree scrolled further down than the swept one opens no late sweep; a tree back at that place that still lacks what a scroll took away, and lists nothing new, is not late content.

**The limit:** what a page draws by itself while it stays scrolled further down than it was swept is not swept again (the ticket's Decisions, 2026-12-26).

| page | step 2 (owner-10) | three readings, 160 | three readings, 159 |
|---|---|---|---|
| 18631 (of 187) | 177 | 187, 187, 187 | 187, 187, 187 |
| 18689 (of 351) | 347 | 349, **347**, 349 | 349, 349, 349 |

**Known gap:** the one 347 (`s3-final2`, 160) is landmarks #0 and lists #0, which read `NEWS, link, FILM, link, TV` on one line where NVDA stops after `NEWS, link`. 18689's four header links (45 to 48) are right in all six. It is not in the full passes `owner-6`, `8`, `9` and `10`. Recording: `~/.local/share/a11ign/dev-loop-a11-971/readings/pass-16/160.0.8195.19/` on `agents`. Not chased (the ticket's Decisions).

The six readings were made on 34eb85c. What changed after it: a rename and a shared helper (67afe4d), and the removal of the off-screen rule, which never fired in a reading.

Twelve pages with a far scroll place or `off screen` stops (18712, 18704, 18111, 18633, 18685, 18174, 18706, 18146, 18132, 18110, 18116, 18659) were read once on a57cf41 and replayed on 67afe4d: no page differed between the two.

## Every row of the plan's table

| page, miss | final cause | before (`owner-9`) and after |
|---|---|---|
| 18135, 5 cut names | DejaVu for Arial, and hidden scrollbars | **fixed** (step 1): 261 to 270 of 279 |
| 18135, `N of 10` (9 stops) | a scroll loads more results; the box loaded the page again | **left** (the ticket's Decisions): the second load loses more on 18657 |
| 18627, stops 3 to 6 | header shown only while scrolled | **fixed** (step 2): 200 to 204 of 205 |
| 18627, `Make a Gift` | **not known**: scrolling before the lists did not mend it | left |
| 18139, `selected` | Chromium selects a focused tab; the tree was read later | **fixed** (step 2) |
| 18139, stop 37 `off screen` | the page scrolls smoothly and NVDA reads first (A11-931) | left, reported |
| 18139, links `Join` and `Sign In`, the typed field | **not known**: a popover Foresay's list has and the fleet's has not; `From` here, `Depart Date` on the box | left |
| 18139, `expanded` or `collapsed` on a combo box (stop 18) | **not known**; differs by reading | left |
| 18602, `Skip to footer` `off screen` (160) | a tree without the link's move to the screen; **comes and goes** | **left** (below) |
| 18663, stop 0 `off screen` | the same kind; **comes and goes** | **left** (below) |
| 18602, form fields 0 and 9, graphic 3, link 1 | the box's read-through ended on `Back to top`; Foresay's sweep finds that button first going back, so its caret stands past it. **Why is not known** | left |
| 18663, 4 `clickable` | click listeners on `main`, added about 0.5 s into the load; the box's records have no `clickable` there, Foresay's tree is read with it. Chromium sends no update for an added listener, so it turns on when the tree was made | left; no recapture, `keep_read_actions` unchanged |

## `off screen` on 18602 and 18663: left

The capture and the corpus walk calm the page (`transition: none !important`), so both skip links are inside the window as they take the focus. The miss is absent from some readings without any change (18663 in all three base readings of this step, 18602 in most), so no gain is claimed. A rule that looked at CSS transitions was built, found never to fire in a reading, and removed (the ticket's Decisions, 2026-12-26).
