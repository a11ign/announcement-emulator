# A11-809 step 3: what Foresay says of the page it read

One fix kept: a focused list item is named from what it holds where the browser was asked for its name too late. Both builds gain 5 units (+0.03 points), and the share is unchanged.

The figures are development figures on seen pages, from a replay, and fill no evidence field (ADR 0047).

## The pass, by replay

No reading was made. The before is `main`'s predictor over the recordings of the baseline `a809-1e`; the after is this branch's, over the same recordings.

| | Chromium 160 | Chromium 159 |
|---|---|---|
| before | 98.2% (14581 / 14846) | 98.2% (14585 / 14846) |
| after | **98.2%** (14586 / 14846) | **98.3%** (14590 / 14846) |
| share of the fleet's units in the figure, before and after | 55.1% (14846 / 26927) | 55.1% (14846 / 26927) |

| set | 160 before -> after | 159 before -> after | share |
|---|---|---|---|
| development | 7537 -> 7537 of 7671 | 7538 -> 7538 of 7671 | 55.4% (7671 / 13854) |
| exam 4 | 2379 -> 2381 of 2412 | 2380 -> 2382 of 2412 | 47.2% (2412 / 5107) |
| exam 5 | 4665 -> 4668 of 4763 | 4667 -> 4670 of 4763 | 59.8% (4763 / 7966) |

* The before equals the live baseline (`replay_pass.py equal`: the figure and every unit are the same).
* 10 units turned right over the two builds: stops of 18662 and 18513. None is newly missed, and no other miss is said differently.
* `dev_loop.py keep`: keep. A replay is deterministic, so it is run once ([`../replay.md`](../replay.md)).

### The recordings and step 2's capture side

The plan decides this step's fixes over step 2's recordings, and step 2 made none. The baseline's recordings are refused by a tree that holds step 2's capture side. Both replays therefore ran in a copy of the tree with `bundle/lean.py`, `results/dev-loop/rounds.txt`, `runtime/axtree.py`, `runtime/incremental.py` and `src/format.ts` as they were at the recorded commit (be73fd9); everything else, the predictor included, was `main`'s or this branch's. So neither figure holds step 2's fixes. The closing reading measures them.

## The fix: a list item's name (P09)

* **Why did Foresay say only `list item`?** The tree had no name for the item, and neither had the browser when it was asked.
* **Why had the browser none?** Blink names a focusable list item from its contents only while it has the focus, and the test's next Tab had moved on before the browser was asked (events 10 to 80 ms apart on 18662).
* **Why did the predictor not make the name?** It took the name from the tree or from the browser's answer alone, though the tree holds what the item holds.

`predict.named_from_contents` makes it from the tree, only where the browser answered with an empty name, for a focusable list item. The rules were read from Chromium's answers on made-up pages: a control is said by its value, a line break is a space, a list marker is left out, a `title` counts only where there is no text, and what an article, a landmark, a group, a menu and the like hold is left out. A first version without that last rule named six items of 18160 that NVDA leaves unnamed; with it they are as before.

Chromium also names some focused generic containers, and no rule was made for them: it gave no name to an editable one or to one round a whole page with landmarks.

## What is left, and why (for the closing table)

No further fix with a proven cause was found on the predictor side.

| pattern | pages | cause | owner |
|---|---|---|---|
| P05 `clickable` | | open (step 2) | closing table |
| P06 `off screen`, the timing part | | open: six rules were tried and dropped, and no new evidence of when the fleet's NVDA reads was found, so no seventh was tried | closing table |
| P07 `selected` on a spin button | 18659 | fixed in step 2 (capture side); these recordings cannot show it | closing reading |
| P07, other state words | 18657, 18662, 18706 | open (`expanded`, `checked`, `unavailable`); a slide show's position is suspected on 18662 and 18706, not shown | closing table |
| P08 | 18662, 18679, 18706 | open. On 18662 the focus speech read the link and not the item, so NVDA+Tab says the level first | closing table |
| P09, sections | 18659, 18685, 18689 | open: a focused section's name. 18689's cards are empty in the saved tree (step 2) | closing table |
| P09, other stops | 18702, 18606, 18710, 18712 | 18702: the words are not in the tree (step 2). 18606: a player's own state. 18710, 18712: open | page state (18606); closing table |
| P11 | 18659 | Foresay's list holds the same controls in another order, but for a help frame the saved copy did not draw. The order is open | closing table |
| P12 | 18608, 18633 | no unit in the figure; open | closing table |
| P13 | 18689 | the missing word is not in the saved tree (step 2) | closing table |
| P14 | 18630, 18659, 18662, 18712 | 18712: a frame the saved copy could not load. 18659: the help frame above. 18662, 18630: open | page state (18712); closing table |
