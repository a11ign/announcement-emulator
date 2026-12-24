# A11-909, step 4 of 4 and closing

Every figure here is a development figure on seen pages, never the production figure, and fills no evidence field (ADR 0047). Counts, ports, causes and control names only.

## Step 4: a container list is compared with the walk the fleet made

Step 3 made the landmarks' part. This step adds the lists and frames: where an earlier walk of the fleet's stopped on its step budget, each is compared with Foresay's walk made under the same step plan, and `status` names it in `movedSweeps`. The worker walks the lists and frames from the top of the page (`anchorFirst`), not from where the caret is as the plan says, so their two walks start at the same place. No unit moves for them.

**This changes the measure.** A figure made before it is not comparable with one made after. No published figure or folder is touched.

Scored from the saved readings of the full pass `owner-3` (commit `3542d93`), the same readings under each measure, with `sweep_plans.py counts`:

| measure | 159 agreed / units | 160 agreed / units |
|---|---|---|
| before cause C (`d3b59f8`) | 27056 / 27396 | 27035 / 27396 |
| landmarks, step 3 (`main`, `ac2344a`) | 27068 / 27396 | 27048 / 27396 |
| lists and frames too, this step | 27068 / 27396 | 27048 / 27396 |

No unit became missed, and no page lost a unit. The units that became agreed are all landmarks: 12 in 159 and 13 in 160. Ten in each are on cause C's six pages (below); the others are one each on 18156 and 18663, and in 160 one on 18163, and none of those had no Foresay text before.

## Misses with no Foresay text, by cause

The causes and counts of the 115 are the plan's, from the pass `owner-2`. Each cause was measured in the step that fixed it, from the readings that step names, so the rows are not one reading of the 115.

| cause | misses | 159 before -> after | 160 before -> after | where |
|---|---|---|---|---|
| A, a Tab that moves nothing | 12 | 12 -> 0 | 12 -> 0 | [step-1.md](step-1.md); 18107 still has stops out of order |
| B, lists read with the page scrolled | 10 | 10 -> 0 | 10 -> 0 | [step-2.md](step-2.md) |
| C, the walk compared | 9 | 9 -> 0 | 9 -> 0 | the table below |
| D, unnamed `<svg>` in a link | 4 | 4 -> 0 | 4 -> 0 | [step-3.md](step-3.md) |
| E, image map | 2 | 2 -> 0 | 2 -> 0 | [step-3.md](step-3.md), which counts 3 -> 0 on the two pages |
| not established when planned | 10 | 1 fixed by B, 9 left | 1 fixed by B, 9 left | link 87 of 18516, [step-2.md](step-2.md); the rest below |
| page state or not Foresay's | 24 | unchanged | unchanged | written reasons below |
| already fixed before this ticket | 44 | - | - | the plan; 18709 and 18540 read again in step 3 |

Cause C, under the old and the new measure (agreed / units, and in brackets the units with no Foresay text):

| page | 159 before | 159 after | 160 before | 160 after |
|---|---|---|---|---|
| 18110 | 205 / 207 (2) | 207 / 207 (0) | 205 / 207 (2) | 207 / 207 (0) |
| 18522 | 340 / 342 (2) | 342 / 342 (0) | 340 / 342 (2) | 342 / 342 (0) |
| 18600 | 358 / 367 (2) | 361 / 367 (0) | 358 / 367 (2) | 361 / 367 (0) |
| 18116 | 289 / 303 (1) | 290 / 303 (0) | 290 / 303 (1) | 291 / 303 (0) |
| 18506 | 289 / 292 (2) | 290 / 292 (1) | 284 / 292 (2) | 285 / 292 (1) |
| 18708 | 238 / 239 (1) | 239 / 239 (0) | 238 / 239 (1) | 239 / 239 (0) |

The one left on 18506 is its text field, which is not one of cause C's landmarks. 18708 is the page whose landmark order A11-889 noted.

## The causes from exam 7's pages (the ticket's Decisions)

19004 305 -> 344 of 351, 19018 301 -> 320 of 320, 19000 236 -> 248 of 248, each the same in both builds ([step-3.md](step-3.md)). 18955 is not established and 18949's content differed; neither was changed.

## Written reasons

| pages | misses | reason |
|---|---|---|
| 18135 | 11 | the feed's set size, 30 and 20: page state (A11-770, A11-781) |
| 18540 | 3 | the browser's offer to describe images, and the graphic beside it (A11-902) |
| 18709 | 1 | the first typed character (A11-865) |
| 18170 | 2 | the fleet read another state of the page (A11-902) |
| 18174 | 2 | links 91 and 92: visited history (A11-865) |
| 18659 | 2 | a third party's help widget the saved page does not build (A11-889) |
| 18712 | 2 | the player's frame does not load from the saved page (A11-865) |
| 18511 | 1 | the second consent banner's state of the page (A11-902); this link was not checked by itself |

## What is left, and its owner

No ticket holds these yet; each is raised as a finding for the board to file.

* 18107's silent Tabs: a tree is read more slowly than the walk presses Tab ([step-1.md](step-1.md)).
* The 9 still not established (18114, 18164, 18166, 18514, 18519, 18521, 18602, 18663, 18679), 18955's 9, and 18978's YouTube document stop ([step-3.md](step-3.md)). `step-3.md` also names 18516's links: it read the `owner-3` recordings, which are from before step 2.
* The full pass that gives the figure under the new measure is the Owner's.

## Row for `results/dev-loop/README.md`

| A11-909 | elements NVDA reads and Foresay leaves out: a Tab that moves nothing, lists read from the scrolled page, image maps and pictures in links, and the walk the measure compares (**the measure changed: earlier figures are not comparable**). [`a11-909/closing.md`](a11-909/closing.md) | #269, #272, #274, #279, this pull request | no full pass after the fixes, so no figure | not read | - | replays and `--only` readings |
