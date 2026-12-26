# A11-991: a feed's results are counted as the box's page had them

DEVELOPMENT figures on seen pages, never the production figure (ADR 0047).

## The cause

18135 had nine Tab stops saying "N of 20" where both fleet readings say "N of 10": results 1 to 9. The second ten are asked for when the page is scrolled near its end. Two causes (the times are the planning run's, from pass `owner-11`'s recording and a plain browser):

* **Results 1 to 8: the page had the second ten too early.** The corpus walk scrolls a page to its end before the Tab walk. The boxes' page had grown too, but their worker loaded it again before the walk (`walkStartReload`).
* **Result 9: the count was read too late.** Its focus scrolls the page, the next batch is asked for, and it arrives about 100 ms later, before the tree that answers the focus has been read.

## What changed

* `capture_viewport.py` marks `walkStart.loadAgain` where both passes of the fleet's records loaded the page again and its links grew while it was swept. The Linux corpus walk loads such a page again. Over the rounds in `rounds.txt` this picks one page today, 18135.
* The page script sends, with a focus, how many elements of the focused element's kind the page shows (`ofKind`). Where the set grew after that, the predictor tells the stop with the earlier position and size.

A new exam's feeds are now loaded again, so its figure is not like for like with earlier ones.

## The readings

`dev_loop.sh --only 18135,18657,18662,18686,18139,18536,18659,18101,18160 --before <pass owner-11>`, twice on the code at `3458a4b`, and once on its base `9ae1317d` to judge what moved. Units agreed, `final-1` / `final-2` / base:

| page | units | 160: owner-11 -> readings | 159: owner-11 -> readings |
|---|---|---|---|
| 18135 | 279 | 270 -> 279 / 279 / 270 | 270 -> 279 / 279 / 270 |
| 18657 | 330 | 327 -> 327 / 327 / 327 | 327 -> 327 / 326 / 326 |
| 18662 | 301 | 299 -> 298 / 298 / 298 | 299 -> 298 / 298 / 298 |
| 18686 | 318 | 314 -> 314 / 314 / 314 | 314 -> 314 / 314 / 314 |
| 18139 | 202 | 198 -> 197 / 197 / 197 | 197 -> 198 / 198 / 198 |
| 18536 | 270 | 270 in all | 270 in all |
| 18659 | 190 | 187 in all | 187 in all |
| 18101 | 123 | 123 in all | 123 in all |
| 18160 | 292 | 291 in all | 291 -> 291 / 291 / 290 |

The six guard pages gained no miss in either reading.

Against `owner-11` (a full pass), these move in a reading of a few pages, and the base reading moves them the same way: 18662 stop 1 (both builds, `history`: where `level 1` stands), 18139 stop 18 (`one reading`: `collapsed` / `expanded`), and on 159 18657 stop 3 (`one reading`, in `final-2` and base).

## Not checked

The readings do not say which of the two fixes each of the nine stops needs. That each does what it is for is held by tests on made-up pages.
