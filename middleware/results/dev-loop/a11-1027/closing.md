# A11-1027: closing note, one row for each unit

Development figures on seen pages (ADR 0047). Counts and short quotes only. The units are the 34 that agreed with the boxes in pass owner-11 and missed in owner-12, on either build, by the passes' unit tables (the ticket counts 32). Step 1 is [step-1.md](step-1.md).

## Step 2: the page says where the focused element stood

At the frame after a focus move, the page tells of an element that stands wholly outside the window (`outsideWindow`). Such a node, off the screen in the tree before the move and in the tree after it where there is one, is `off screen` whatever else moved. Nothing is told where a box that could scroll asks for `scroll-behavior: smooth`, as that scroll is still under way at the next frame.

**The check before the rule** (`--only 18141,18146,18180,18705,18115,18130,18160,18510`, the note alone): every one of 117 notes reached its focus move in time. The note was on 18146's and 18705's moves and on none of the skip links of 18115 (stops 1 and 2), 18130, 18160 and 18510.

## The final reading

`dev_loop.sh --only 18130,18133,18137,18139,18141,18146,18174,18180,18509,18538,18540,18602,18679,18685,18705,18115,18160,18510 --record`, with step 1 and the rule, against pass owner-12. It was read before the smooth-scroll exception was added; none of the pages it read asks for a smooth scroll. 28 of the 34 units agree on both builds.

| unit | 160 | 159 | why it cannot, or what settled it |
|---|---|---|---|
| 18130 stops 13 | miss | agree | a combo box's `expanded` / `collapsed`, which varies between readings. No rule |
| 18133 links 0 | agree | agree | |
| 18137 stops 0 | agree | agree | |
| 18137 stops 1 | agree | agree | |
| 18139 stops 16 | miss | agree | `expanded` / `collapsed` of a combo box, varies between readings. No rule |
| 18139 stops 18 | agree | miss | the same, the other way round. No rule |
| 18141 formFields 0 | agree | agree | step 1 |
| 18141 formFields 20 | agree | agree | step 1 |
| 18141 graphics 0 | agree | agree | step 1 |
| 18141 headings 0 | agree | agree | step 1 |
| 18141 links 0 | agree | agree | step 1 |
| 18141 stops 40 | agree | agree | varies between readings |
| 18146 stops 0 | miss | agree | on 160 the stop was told without the page's `focusin` for that link (the replayed record holds no focus geometry), so the note could not be read. A rule on the trees alone was rejected (skip links) |
| 18146 stops 1 | agree | agree | step 2's note |
| 18146 stops 2 | agree | agree | step 2's note |
| 18146 stops 3 | agree | agree | step 2's note |
| 18146 stops 12 | agree | agree | step 2's note |
| 18174 links 47 | agree | agree | |
| 18174 links 87 | agree | agree | |
| 18174 links 88 | agree | agree | |
| 18180 graphics 4 | agree | agree | a tooltip the page adds to the focused link; varies between readings |
| 18180 landmarks 1 | agree | agree | the same |
| 18180 links 27 | agree | agree | the same |
| 18180 lists 0 | agree | agree | the same |
| 18509 stops 88 | agree | agree | |
| 18538 links 46 | agree | agree | step 1 |
| 18540 formFields 5 | agree | miss | the boxes say `button`, Foresay `button, collapsed`; on owner-12 it was the other build. Varies between readings. No rule |
| 18602 landmarks 7 | miss | miss | the boxes say `content info landmark, clickable`, Foresay reads the field's first line after it. Why that line holds no text on the boxes is not established. No rule |
| 18679 links 84 | agree | miss | Foresay lists no such link on 159 in this reading and owner-12's. Cause not established; agrees on 160. No rule |
| 18679 links 85 | agree | miss | the same |
| 18685 stops 88 | agree | agree | |
| 18705 field 0 | agree | agree | step 2's note |
| 18705 stops 2 | agree | agree | step 2's note |
| 18705 stops 3 | agree | agree | step 2's note |

**Replay** of main against step 2 over pass owner-12, stopped by the ticket's Decision ("Stop step 2's compare_replays of pass-owner-12 now") with 5 of 14 recordings finished, all 5 the same on both sides, so no unit was lost in them. Finished: 160.0.8195.19 pages-003; 159.0.8154.6 pages-002, pages-003, pages-005 and pages-007. Of the 15 pages asked for, those compared are 18174 and 18180 (both builds) and 18137, 18139, 18141, 18146, 18538, 18540, 18679 and 18685 (159 only). Not replayed on either build: 18130, 18133, 18509, 18602 and 18705; all five are in the final reading. The next full pass (owner-13) is the proof for the rest. The replay ran the branch as it was before the review's two fixes, which are in the page listener; a replay does not run it.

**Units that A11-1030 also lists:** the note settled 18705 `field` 0 and `stops` 2 (and `stops` 3, this ticket's). Its pages 18104, 18117, 18145, 18501, 18608 and 18660 and 18139 `stops` 37 were not judged here.

**Outside these units:** on 18602 (159) `stops` 2 is missed with the same words on both sides (its class is `order`). Guard pages 18113, 18179, 18502 and 18609 gained no miss. `lists` 3 of 18141 is still missed, as in owner-12.
