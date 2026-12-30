# A11-1142: a stop is not told from a tree that shows the page after the next key (30 December 2026)

Rule `stop-states`. Base `e55c4293`. Counts, ports, causes and control names only.

## Cause

A combo box that its page shuts when the focus leaves was said `collapsed` where the boxes say `expanded` (18128 stop 2, 18130 stop 13). The state had been read in time: the page's own note said `expanded`. A tree begun after the note was then preferred to it, whatever it showed, and one begun after the next Tab showed the combo box shut again. Whether a tree began between the focus and that Tab was up to the host's load.

A tree now stands against the note only if it was begun after the note and shows the control while it still had its turn (`predictor/control_note.py` `shows_the_turn`). The turn ends at the first key or focus move the page tells after the stop's `focusin`. No wait is added or changed.

## Generated pages

`sample-suite/pages/a11-1142/expanded.html`, six cases, against what the fleet's NVDA said (job `fj-20261230T023119Z-1e8c73`, one box). All six agree on the branch. On the base `leaves`, `timer` and `tab-key` are said `collapsed`.

## Ten readings of 18128 and 18130, both builds (`dev_loop.sh --only`, `SHARDS=3`)

All ten agreed on every unit of both pages on both builds (18128: 256 of 256; 18130: 158 of 158). In most of them the answering tree began before the next Tab. It began after it in these, all of which agreed:

| page | build | runs |
|---|---|---|
| 18128 | 160 | 3, 4, 5, 10 |
| 18130 | 160 | 9 |
| 18130 | 159 | 10 |

18128 on 159 had no such run. The replay of owner-17 covers it: 18128 stop 2 on 159 goes from `collapsed` to `expanded`.

## Replays against the base

| pass | pages | recordings that differ |
|---|---|---|
| owner-14, -15 | 18128, 18130, 18139, 18141, 18634, 18505, 18153, 18627 | none |
| owner-16 | the same | 18128 and 18141, both builds |
| owner-17 | the same | 18128 both builds, 18130 on 160, 18141 on 159 |
| owner-17 | 18101, 18104, 18111, 18133, 18160, 18173, 18514, 18519, 18521, 18527, 18536, 18626, 18657, 18659, 18704, 18705 (those with the most `expanded` and `collapsed` units) | 18101 on 160 |

`--changed` cannot pick pages for these functions, so the pages were named.

What differs:

| page | NVDA+Tab | focus announcement |
|---|---|---|
| 18128 | `collapsed` to `expanded` | `collapsed` to `expanded` |
| 18130 | `collapsed` to `expanded` | unchanged |
| 18141 (owner-16, -17) | unchanged | `expanded` to `collapsed` |
| 18101 | unchanged | `expanded` to `collapsed` |

Against the boxes (owner-17, `replay_pass.sh`): 18128 stop 2 on 159 and 18130 stop 13 on 160 are now agreed, and no unit that agreed on the base misses on the branch.

**The focus announcement is not checked against the boxes.** No channel of the figure holds it, and the box captures do not record it. On 18141 and 18101 it now comes from the page's note taken at the focus, which the page takes before its own focus handlers have run, where before it came from a tree begun after the next key. NVDA reads the state when it handles the focus event, so `expanded` is likely what it says, and this direction is likely a loss in the cases where the next key comes before a tree. The note's moment is a matter for the capture code, which this change does not touch.

The recordings of owner-14 and -15 hold no note of a control (they predate it), so no rule that reads the note changes them: 18128 stop 2 and 18141's combo box are still said `collapsed` there on both sides in places.

## One reading of 18139, 18141 and 18634 against owner-17

18139: 202 of 202 units on both builds (owner-17: 201). 18141: 210 of 210. 18634: 134 of 135 on both builds (owner-17: 134 on 160, 135 on 159). The unit newly missed on 159 is 18634 stop 22, a counter in a link's name, once. A replay of this reading's own recording gives the same answers on the base and the branch, so the change does not cause it.

## 18139 stop 18

The plan expected this stop to be lost in the replays of owner-14 and -15. It was not: every replay of 18139 is the same as the base's. In owner-17 it misses on both builds; in the reading above it agreed on both.
