# A counter's old number, and the carousel arrows (A11-1008)

Development pages, SEEN: not the figure. Both fleet builds, 160.0.8195.19 and 159.0.8154.6.

This note replaces what `../a11-996/closing.md` says of the carousel arrows: the recordings do hold the disabled states.

## The counters (18634)

The numbers count up over 600 ms when scrolled into view. The tree that answered the move was read after the test had tabbed on, when the page had set them back to 0.

| build | stop | name at the focus | answering tree, after the move | its focus is on | its name |
|---|---|---|---|---|---|
| 160 | 23 | 10 TH | +1675 ms | another link | 0 TH |
| 160 | 24 | 18 TH | +1290 ms | another link | 0 TH |
| 159 | 23 | 10 TH | +1527 ms | another link | 0 TH |
| 159 | 24 | 18 TH | +1127 ms | another link | 0 TH |

The name at the focus is now told where the tree may show the element without the focus (`predictor/names.py`, `renamed_on_focus`). "The tree is older than the move" would have changed neither stop.

Stop 22 stays missed: its name at the focus is still "0 ST", and the boxes say "1 ST".

## The carousel arrows: no rule, three units left

| page | the `load` sweep's tree (160) | first tree with "next" disabled at the list's end (160) | why it is there |
|---|---|---|---|
| 18123 | `...263896` | `...293180`, 29 s later | the test's Tab walk scrolled the list |
| 18167 | `...233365` | `...312932`, 80 s later | the same |

(159: 30 s and 79 s.)

Taking an arrow's state from a tree in which the item the sweep met last is in view fits 18123 formFields 2 and 24, 18167 formFields 5, and 18167 formFields 6. But no tree shows the list's end when the sweep is made and told: those trees exist only because the test later tabs through the list. In a test that does not, the rule would do nothing. So no rule can be stated from what the recording holds at the sweep.

## Units, before and after

Live reading of the pages asked for and the guards (`dev_loop.sh --only 18634,18123,18167`, 10 min 23 s). Before: pass owner-11 (commit `9ae1317d0f`). The same on both builds.

| page | before | after |
|---|---|---|
| 18634 | 132 of 135 | 134 of 135 (stops 23 and 24 agree; 22 left) |
| 18123 | 325 of 329 | 327 of 329 (formFields 2 and 24 left) |
| 18167 | 289 of 290 | 289 of 290 (formFields 5 left; 6 agrees) |
| 18113, 18137, 18179, 18502, 18510, 18609 (guards) | | no miss gained, the same units |

18123's gain is stops 66 and 67 ("off screen"). It is not claimed for this change: the before pass is at an older commit, and 18123 was not replayed.

## Replay

Recordings of pass owner-11, the base of this change against this change, `replay.py --report-focus --no-sweeps`.

| build | batch | records | changed |
|---|---|---|---|
| 160 | pages-006 (18634, 18609) | 2767 | 2: stops 23 and 24, now the boxes' text |
| 159 | pages-006 | 2792 | the same 2 |
| 160 | pages-000 (18107) | 2969 | none |
| 160 | pages-004 (18506) | 2750 | none |
| 160 | pages-003 (18182, 18167) | 3019 | 13, all on 18182: names of the focused node; one `repeatFocus`, a calendar day's "4" said with its month and year, on a move no stop is scored on |

Not replayed: 160's pages-001, pages-005 and pages-007, and 159's other batches.

## One limit

`text` of the same record (what NVDA reads from the page's content as the focus arrives) still says "0TH": only the focused object's name is corrected. No unit is scored on it.
