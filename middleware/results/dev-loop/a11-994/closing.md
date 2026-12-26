# `off screen` at the stops left after owner-11 (A11-994)

Live `--only` readings on the agents host, Chromium 160.0.8195.19 and 159.0.8154.6, pages served from the saved set. The base is `38e1c86`. Reading 1 is the change on every page; reading 2 reads the pages that moved, again. Development pages, SEEN: not the figure.

## The units

| page, stop | says `off screen` | 160 base → 1 (→ 2) | 159 base → 1 (→ 2) | result and cause |
|---|---|---|---|---|
| 18123 66, 67 | Foresay only | miss → agree → agree | miss → agree → agree | **fixed**: a tree of the move has the slide on screen and unclipped, and is now asked before the clipped-in-both rule |
| 18145 0 | boxes only | miss → agree → agree | miss → agree → agree | **fixed**: the box that clips the link lies outside the window |
| 18539 18 | boxes only | agree → agree → agree | miss → agree → agree | **fixed**: past the right edge of a window that did not scroll sideways. It varies on the base |
| 18511 84 | boxes only | agree → agree | agree → agree | agrees on the base already |
| 18145 1 | boxes only | miss → miss → miss | miss → miss → miss | not fixed, cause: both trees have it off screen, and the list of skip links slides between them, which the rules take for a scroll |
| 18608 0 | boxes only | miss → miss | miss → miss | not fixed, cause: the target of a Tab NVDA moves, above the page's start in every tree, and the page scrolled, which the rules take for a scroll that brought it in. See below |
| 18117 0 | boxes only | miss → miss | miss → miss | not fixed, cause: also such a target; the tree before is older than the scroll and has the link on screen, the tree after has it in the fixed header above the window |
| 18660 12 | boxes only | miss → miss → miss | miss → miss → agree | not fixed on 160, cause: the verdict follows where Foresay's browser has the page scrolled. In reading 1 the window started at 2426 and part of the frame (2023 to 2590) was in it; in owner-11 it started at 898. The frame rule gives `off screen` only where the frame is out of the window |
| 18144 0 | Foresay only | miss → miss | miss → agree | not fixed (it varies), cause partly known: the target of a moved Tab, off screen at (-1, -7) in every tree; a `:focus` style shows it on the fleet, and Foresay's browser never focused it |
| 18104 21 | boxes only | miss → miss | miss → miss | cause not found: a frame's document, 14 px of whose frame is in the window |
| 18511 83 | boxes only | miss → miss | miss → miss | cause not found: the element is in no tree around the move |
| 18139 37 | boxes only | miss → miss | miss → miss | cause not found: a focusable paragraph of no height, off before the scroll and on after it |
| 18626 76 | Foresay only | miss → miss | miss → miss | cause not found: a button of 0x0, which Foresay calls off screen by A11-740's rule and the boxes do not |

## The rules

| rule | where | test class |
|---|---|---|
| what the clipping boxes leave of a focusable element, outside the window, is off screen | `axtree.py` `left_outside` | `WhatTheClippersLeave`, `WhatTheClippersLeaveLeavesAlone` |
| a tree of the move that shows a clipped element beats "clipped in both trees" | `predict.py` `stays_off_screen` | `SeenBetweenTheTrees` |
| a frame's document is off screen where its frame is | `in_a_frame_left_off_screen` | `AFramesDocument` |
| an element that arrives hidden and off screen stays off | `arrived_off_screen` | `AnElementThatArrivesHidden` |
| a box right of a window that did not scroll sideways stays off | `right_of_the_window` | `AScrollThatCannotBringItIn` |

The frame rule and the arrival rule move none of the units above in a reliable way: 18660 follows the scroll, and 18511 84 agrees on the base.

## Tried and taken back

A replay of the base recordings, the predictor alone:

* **Left or right of the window, in both trees.** It lost skip links that a focus style moves in from the left (18160, 18604, 18663). Only the right side is kept.
* **Above the page's start as well.** It fixed 18608 0 on both builds and lost 18130 1 on both, a skip link that the boxes have on screen. Nothing read here tells the two apart, so it is not in.

## The other units that moved

| unit | seen | reading |
|---|---|---|
| 18146 stops 1, 2 ("The Latest", "Politics") | agree on the base, miss in some readings of the change | the link is off screen at one place in both trees. A block beside it slides from x -155 to -70 between them, so something "came on screen" and `stood_still` gives way (A11-781). On the base both stops agreed in both of its readings, and on the change each reading lost at least one of them. What was checked: the base's predictor, replayed over the change's recordings, misses them too; and of 17357 boxes seen at the same place and scroll in the base's and the change's trees, none has a different off-screen flag. So nothing in the change was found to cause it, and why the change's readings catch the slide more often is not explained |
| 18146 stops 0, 12 | differ between readings | stop 12 also differs between the two base readings |
| 18130 3, 13; 18516 0; 18139 18; 18626 typed 0 | differ in one reading of two or on one build | 18130 3 is the unit the ticket leaves out |

The guard pages gained no miss in either reading.
