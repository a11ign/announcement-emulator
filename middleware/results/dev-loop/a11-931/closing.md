# `off screen` on Tab stops: two causes, both in the predictor (A11-931)

Development pages, SEEN: no figure here is a production figure and none fills an evidence field (ADR 0047). Counts, ports, causes and control names only. 2026-12-24.

## Result

18116 (12 stops), 18633 (8) and 18659 (5) have no `off screen` miss left in either build, read again after merging `main`. 18662's stop 24 is fixed by the first cause below. The other stops are written below, some with their cause and some only with what was ruled out. No `off screen` miss was gained on any of the 30 pages read.

## The two causes

NVDA says `off screen` of a browser's element that carries `STATE_SYSTEM_OFFSCREEN` (`IAccessibleHandler/__init__.py:227`), which Chromium sets in `BrowserAccessibility::IsOffscreen`. So both causes are about where Chromium has the box when NVDA asks.

**A box of no size is not always a point (18116, 18659).** Chromium gives a box of neither width nor height 1 pixel on a side where it stands at or past an edge of a box that clips what it holds (`AXTree::RelativeToTreeBoundsInternal`, Chromium 159 and 160). With one side given it is not a point, and NVDA does not say `off screen`. 18116's carousel links stand flush with the top of their clipping box. 18659's `One-time` radios stand at a `y` past the height of their section. `axtree.Dom.widened_by_clipper` does the same. With both sides given, the box lies outside the clipping box and stays off screen.

**The page moves the link away as it takes the focus (18633).** The page's focus handler moves its carousel track at once (no transition) after the browser has scrolled the clipping box, and the link ends wholly outside it. NVDA reads it there. Foresay's trees are read 230 to 380 ms after the Tab, about as long as the gap between Tabs, so the tree "after" stops 72, 74, 76, 78 and 80 was read after the next focus had moved the track again. No rule over the trees can say it. The page listener notes the inline `transform` of what has one at the Tab `keydown`, compares it as the element takes the focus, and marks the `focusin` `carriedAway` (cdp.py `LISTENER`, `predict.stays_off_screen`). Not seen by it: a track moved by a `focusin` handler, by a class, or with no Tab.

**Listeners of its own were tried and dropped.** The first shape added a `focus` and a `focusin` listener on the window. With them, the embedded video frame of 18104 told nothing of its own focus in all 8 readings of a build (four runs), and without them it did in 5 of 6. Reading no computed style in them, and leaving the frame out, changed nothing. Why a listener does that was not established: a local browser with the same script heard the frame. The check now runs in the listeners the runtime already had. The stop is a miss with and without them, so no unit changed.

Tests: [`test_a11_931_off_screen.py`](../../../runtime/test_a11_931_off_screen.py), each cause with the cases beside it that must not change.

## How it was read

`dev_loop.sh --only <24 pages> --record --primary-only` (6 guard pages beside them), on `main` (303b756) and on the branch against that reading, both builds. The change is on the capture side (`axtree.py`, `cdp.py`), so a replay of the saved recordings is refused and **the pages not read here were not checked**. No fleet job was run.

The base reading is of 303b756. The 30-page branch reading is of c296795, whose first cause is the one kept. The carried-away check was rewritten after it, so 18633, 18662 and 18146 were read again, and 18116, 18633, 18659 and 18104 once more with `main` (653442b) merged. The other 26 pages were not read with the rewritten listener.

| page | 160 before -> after | 159 before -> after |
|---|---|---|
| 18116 | 291 -> 303 / 303 | 291 -> 303 / 303 |
| 18633 | 287 -> 295 / 295 | 287 -> 295 / 295 |
| 18659 | 182 -> 187 / 190 | 176 -> 187 / 190 |
| 18662 | 293 -> 294 / 301 | 297 -> 298 / 301 |
| 18146 | 282 -> 282 / 283 | 282 -> 282 / 283 |

18659's 159 base reading drew another product in an advertised slot, which is six of its eleven units; five are the radios.

## The other pages

| page (stops) | what is left | cause, or what was ruled out |
|---|---|---|
| 18626 (76, `Ask NOVA` button) | Foresay says `off screen`, NVDA does not | **Not established.** The button is a chat widget that the page hides at load (`display: none`) and shows by script; Foresay's trees hold it with no size. Ruled out: the clipping quirk above (no box above it gives it a side). |
| 18662 (24) | fixed | The first cause. |
| 18144 (0, skip link) | Foresay says `off screen`, NVDA does not | **Not established.** It is the page's first Tab, and no tree read before the move holds the link. Ruled out: both causes above. |
| 18145 (0, 1, 102, skip links) | NVDA says `off screen`, Foresay does not | Stop 1: the link is moving as it is read. Trees show it at `y` 145, 49 and -35 around the Tab, on screen until after the next one. NVDA read it off screen; Foresay has no position of it at the moment of focus. 0 and 102 are skip links of the same page; their trees were not read out one by one. |
| 18146 (1) | NVDA says `off screen`, Foresay does not | **Not established.** One reading of the branch had it right on 160, two later ones did not, so it turns on timing. Ruled out: a box of no size. |
| 18501 (71, skip link) | NVDA says `off screen`, Foresay does not | The link is at `x` -15984, left of the page's origin, and both trees say off screen. The page scrolls to its top as the link takes the focus, so the rule takes it as scrolled into view; no scroll can reach it. A rule that reads "left of the origin is off" would turn 5 stops right over the dev readings and risk 13 where NVDA did not say it: **not added**. |
| 18511 (83) | NVDA says `off screen`, Foresay does not | **Not established.** Ruled out: a box of no size, and a track moved by the page. Stop 84 (`Why Wesleyan`) differs from reading to reading: its link is in no tree read before the move. |
| 18104 (21, a framed document) | NVDA says `off screen`, Foresay does not | The stop is the video frame's own document, which Foresay judges by the frame's tree; where the frame stands in the page is not in it. The same as 18660. |
| 18139 (37, a paragraph) | NVDA says `off screen`, Foresay does not | The page scrolls smoothly (`y` 287, 932, 1549) around the stop, and NVDA reads it before the scroll arrives: the case of pass 12, whose rule is not tried again. |
| 18660 (12, a framed document) | NVDA says `off screen`, Foresay does not | The frame's tree gives the frame's own document box, at 0,0. Where the frame stands in the page, which scrolls from 886 to 2432 around the stop, is not in it. |
| 18705, 18115 (110) | none | No `off screen` miss in either reading here, before or after. |
