# A11-1039: closing note

Development figures on seen pages (ADR 0047). Counts, ports and causes only. Exam 8's published figure does not change.

## The cause on 19090

41 Tab stops, the same on both builds, had NVDA's `off screen` and not Foresay's. The page's timing decides neither cause.

- **40 stops (20, 22, 24 to 148), links with a width and no height** (1080x0, 525x0, 340x0), flush with the top of a slide track and its viewport, both `overflow: hidden`. In the recorded reading's trees the place is inside the window when the tree is read (stop 24: top 249, page scrolled to 0; stop 88: top 2873, scrolled to 2415), and the box has no height in any tree. Chromium (`AXTree::RelativeToTreeBoundsInternal`) gives the missing side 1 pixel at an edge of a box that clips its children; the box then meets no part of it and is off screen. Foresay did this for a box with neither side only (A11-931).
- **Stop 21, a slide of 1080x600 that the carousel's viewport cuts off whole**, inside the window (left -680, viewport from 400). The tree after the move has it clipped, not off screen, as it has stops that NVDA reads on screen. The page now says it at the frame after the focus (`cutOff`).

A11-1027's and A11-1030's notes settle neither: both ask for a box with a width and a height that stands wholly outside the window.

## The reading

`dev_loop.sh --only` on the 27 pages of the plan, `--record`, both builds, this branch with A11-1030's. Before: exam 8's score (`5b8ba230`) for the 19xxx pages, pass `owner-12` (`ce16e1a4`) for the rest.

| page | 160: before → after | 159: before → after |
|---|---|---|
| 19090 | 308/352 → 349/352 | 308/352 → 349/352 |
| 19044 | 232 → 232/232 | 232 → 232/232 |
| 19046 | 259 → 260/261 | 260 → 261/261 |
| 19093 | 242 → 242/243 | 242 → 243/243 |
| 19096 | 287 → 287/289 | 287 → 288/289 |
| 19109 | 289 → 289/289 | 289 → 289/289 |
| 19110 | 46 → 52/52 | 46 → 52/52 |
| 19115 | 260 → 261/262 | 260 → 261/262 |

All 41 stops of 19090 agree on both builds. The three units of 19090 still missed are two lists and one landmark that Foresay has no line for; they were missed in the exam.

The other 19 pages agree as before except as below. Guard pages gained no miss. Rule 1 also settles 18139 `stops` 37 (a paragraph of 436x0), on both builds.

## Units that agreed before and miss now

Neither rule fired on any of them (no `cutAtEdge` on the node, no `cutOff` on the event), so none is this change's.

| unit | build | what it is |
|---|---|---|
| 18511 `formFields` 14, `stops` 19 and 21 | 160, 160, 159 | a video player's state (`Play`/`Pause`, the slider's value) |
| 18139 `stops` 16 | 160 | `expanded` / `collapsed` of a combo box, which varies between readings |
| 18602 `stops` 2 | 160 | same words on both sides (class `order`) |
| 18688 `field` 0 | both | Foresay says `off screen`; the move carries A11-1027's `outsideWindow`, which is newer than `owner-12` |
| 19096 `links` 49 | 160 | Foresay has no line for the link |

## The other single stops

| unit | 160 | 159 | note |
|---|---|---|---|
| 19096 `stops` 0 | agree | agree | |
| 19115 `stops` 30 | agree | agree | |
| 19046 `field` | agree | agree | |
| 19093 `stops` 34 | miss | agree | Foresay says `off screen` of a link at 1207, below the window, in both trees. No rule; filed |

## After the reading

A review asked that nothing be told of an element that it, or a box above it, is still gliding (as for `carriedAway`). That changes the page's note alone, so 19090, 19115 and 18633 (where the note fires) were read again.

The second reading (`--only 19090,19115,18633`, the final code) gave the same figures on both builds: 19090 349/352 with all 41 stops, 19115 261/262, 18633 295/295. The note was on stop 21 of 19090 and nowhere else on that page.
