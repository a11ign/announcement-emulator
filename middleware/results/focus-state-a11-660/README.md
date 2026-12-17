# `off screen`, `expanded` and `selected` on a Tab stop (A11-660)

Both fixes were tried and both were **dropped by the development loop's keep rule** on the primary set, `results/frozen-pages-1920x1080` (Chromium 160.0.8195.19, 8907 units, 60 pages compared). Neither change is in the runtime. What stays is the made-up page, its spec and recording, and a replay test that pins what the runtime says today. Method: [dev-loop README](../dev-loop/README.md), [replay](../dev-loop/replay.md). These are development figures on seen pages and fill no evidence field.

## The recheck of `off screen` at 1920x1080

The recorded reading is the one of this pull request (pass 24, cause 1's rule on). Its "before" is main's predictor replayed over the same recordings. Units where exactly one of the fleet and Foresay says `off screen` (185 units have the fleet saying it):

| | fleet says, Foresay not | Foresay says, fleet not |
| --- | --- | --- |
| main, scroll-behavior auto | 13 (7 miss, 4 page-state, 2 fleet-differs) | 5 (3 miss, 2 page-state) |
| main, smooth scrolling | 34 (23 miss, 7 page-state, 4 fleet-differs) | 12 (10 miss, 2 page-state) |

So 30 units are misses where the fleet says it and Foresay does not; 23 of them are on smooth-scrolling pages (a race the dev-loop README measures, out of scope). Only 7 are on pages with `auto` scrolling.

## Cause 1: a box wholly left of or above the page is `off screen` (replay, predictor only)

Rule: in `stays_off_screen`, a node off the screen before the move whose box in the first tree 100 ms after it lies wholly left of the page (`left + width <= 0`) or wholly above it is off the screen whatever the page scrolled.

| | units agreed | figure |
| --- | --- | --- |
| main (replay) | 8530 of 8907 | 95.8% |
| with the rule (replay) | 8530 of 8907 | 95.8% |

`dev_loop.py keep`: **drop**, "the figure rose on no Linux build". The rule fixed 3 of the 7 `auto` misses (fleet says, Foresay not: 7 to 4), and made 7 new wrong ones the other way (Foresay says, fleet not, `auto`: 5 to 13; 2 to 9 of them page-state). A replay is deterministic, so no second run. Why the new wrong ones: a box that sits left of the page in the tree read after the move is not always one the fleet's NVDA calls off screen (the fleet's window and the page's own handlers differ). Not retried here.

## Cause 2: the selection and `expanded` as the browser had them (recorded reading)

Change: `Resolution` also asked the held element for `[selectionStart, selectionEnd]` and the AX node's `expanded`, and `focused_on` laid them over the node of a tree read before the move.

| | units agreed | figure |
| --- | --- | --- |
| main | 8530 of 8907 | 95.8% |
| with the change (live reading, 4 workers) | 8492 of 8907 | 95.3% |

`dev_loop.py keep`: **drop**, "fell by 0.43 points", which is over the 0.3-point margin, so no second run (the plan's stop rule). Units attributed to Foresay rose from 275 to 312. Caveat: the "before" is a replay of main over a reading and the "after" a live reading, and the cause was not isolated further.

## 159, for the record

Final tree (no runtime change), one reading: 159.0.8154.6 8527 of 8907 units = 95.7%. It decides nothing.

## What the fixture shows

`sample-suite/pages/misses/focus-state.html` has six stops. `test_focus_state.py` replays `devtools-focus-state.jsonl.gz` and pins NVDA's strings for them. They all pass on main too: in a headless Chromium walk with 400 ms pauses the tree the move is spoken from already has the selection and the opened list, and a link in a drawer is `off screen` because no scroll happens between the two trees. The ticket's faults need the timing of a real page and the fleet's browser, and could not be shown by the fixture; only the loop measures them. Chromium here does not scroll vertically towards a box left of the page, which is the premise of pass 21's diagnosis.

Follow-ups: the figures above are the follow-up record for each dropped cause (the plan asks for none to be retried in this pull request).
