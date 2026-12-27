# A11-1030: closing note, one row for each unit

Development figures on seen pages (ADR 0047). Counts and short quotes only.

## The cause at `stops` 0

NVDA moves the first Tab of these pages itself, to the link after the skip link the browser focuses. That link has no `focusin` of its own, so no note from the page reached it, and the trees round the Tab read it as on the screen, or as scrolled into view. The page now tells, at the browser's `focusin`, of the next element the Tab key reaches (`nextOutside`) where all of these hold: it has a size and stands wholly outside the window; no scroll can bring it in (it is in a box fixed to the window, or ends before the document begins, with no scrolling box between); no style rule for the focus can move or size it or a box round it; and every sheet can be read. The rule believes it for NVDA's target only, unless a tree of the move shows that node on screen.

## How it was read

* **Reading:** `dev_loop.sh --only` the 8 ticket pages and 18 control pages (with the guard pages, 31), `--record`, both builds, `DEV_LOOP_HOME` of this ticket's own. BEFORE is pass owner-12, which lacks what `main` gained since (A11-1027).
* **Replay:** `compare_replays.py 81137227` over that reading (the branch point against the branch, same browser input): 12 answers, 4 recordings differ, and the differences are one line each: the first focus of 18117 and of 18608, on both builds. Nothing else of 62 page reads differs. The replay does not run the page's listener, so it says what the rule does with the notes the branch's listener sent.
* A first reading was stopped unfinished after review found the rule also applying to the browser's own focused element. Its figures are not used.

## The units

| unit | 160 | 159 | what settled it, or why it cannot |
|---|---|---|---|
| 18117 stops 0 | agree | agree | the new note |
| 18608 stops 0 | agree | agree | the new note |
| 18145 stops 0 | miss | agree | no new note: the link is only partly outside the window in Foresay's browser (in a probe, y -47, height 92), and both notes ask for wholly outside. The replay gives the same on `main`, so 159's agreement is the page's variation |
| 18145 stops 1 | miss | miss | the link has its own `focusin`, but stands only partly outside the window in Foresay's browser (in a probe, y -35, height 68), so A11-1027's `outsideWindow` is rightly not sent. The boxes' window has it off the screen. No rule: a link with 33 px in the window cannot be called off screen |
| 18501 stops 71 | agree | agree | already on `main` (A11-1027); the replay gives the same |
| 18705 field 0 | agree | agree | already on `main` (A11-1027) |
| 18705 stops 2 | agree | agree | already on `main` (A11-1027) |
| 18705 stops 3 | agree | agree | already on `main` (A11-1027) |
| 18104 stops 21 | miss | miss | a frame's document. A11-994 found 14 px of its frame in the window. Chromium decides a node's off-screen state in `ax_tree.cc`, which the local source copy does not hold; no measure was found that separates this from frames that agree. No rule |
| 18660 stops 12 | miss | miss | a frame's document. A11-994 found that the verdict follows where Foresay's browser has the page scrolled. No rule |
| 18139 stops 37 | miss | miss | a focusable paragraph of 436 x 0, off the screen before the move and on it after. No rule: stops with a box of no height or width that are on the screen, and that the boxes do not call off screen, are common (18106 `stops` 80 to 86, twelve on 18111, 18513, 18164, 18676, 18678, 18688), and the one other found going from off to on (18146 `stops` 103) is on screen for the boxes. A rule would rest on one page |

## The control pages

Agreed units of all units, pass owner-12 then this reading. A change here that the replay does not show is the live page's, not this change's: the replay shows none on any control page.

| page | 160 | 159 | note |
|---|---|---|---|
| 18107 | 326 → 326 of 326 | 326 → 326 of 326 | |
| 18115 | 302 → 302 of 302 | 302 → 302 of 302 | |
| 18123 | 327 → 327 of 329 | 327 → 327 of 329 | |
| 18130 | 157 → 157 of 158 | 156 → 158 of 158 | varies |
| 18144 | 333 → 333 of 334 | 333 → 333 of 334 | `stops` 0: Foresay says `off screen`, the boxes do not, as before. Not from this change |
| 18146 | 279 → 283 of 283 | 279 → 283 of 283 | `stops` 0 agrees on both |
| 18156 | 262 → 262 of 262 | 262 → 262 of 262 | |
| 18160 | 291 → 291 of 292 | 291 → 291 of 292 | |
| 18500 | 182 → 182 of 182 | 182 → 182 of 182 | |
| 18506 | 291 → 290 of 292 | 292 → 290 of 292 | no note on this page. `stops` 0 and 1 gain or lose `off screen` between readings, and `stops` 6 changes word order |
| 18510 | 130 → 130 of 130 | 130 → 130 of 130 | |
| 18516 | 138 → 138 of 138 | 138 → 138 of 138 | |
| 18521 | 155 → 155 of 156 | 155 → 155 of 156 | |
| 18540 | 152 → 153 of 153 | 153 → 153 of 153 | |
| 18602 | 205 → 205 of 209 | 205 → 205 of 209 | |
| 18604 | 194 → 194 of 194 | 194 → 194 of 194 | |
| 18663 | 243 → 243 of 243 | 243 → 243 of 243 | |
| 18706 | 180 → 180 of 180 | 180 → 180 of 180 | |

On the ticket's own pages, one unit outside its list is missed in this reading and agreed before: 18145 `stops` 102 (the skip link after the last control) on 160, and on 159 too. That page has no new note, the replay gives the same on `main`, and A11-999 recorded that its word varies between readings.

The guard pages gained no miss.
