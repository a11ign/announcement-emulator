# The special cases of `off screen`, after the one rule (A11-1048, step 2)

The rule is in `middleware/runtime/predictor/off_screen.py`, whose head states it. It has two parts. **What** Chromium calls off screen is `ax_tree.cc:995-1143`, now walked over the DOM's boxes by `box_off_screen`. **When** NVDA reads it is at NVDA+Tab (`source/globalCommands.py:2966`, `states.py:62`), after the scroll on focus (`element.cc:9048/9232`). Foresay reads its trees at other times, so the cases that stay are all of the second part.

Short file names are [rules.md](../../../docs/rules.md)'s. `element.cc` is `third_party/blink/renderer/core/dom/element.cc`.

## Gone: `box_off_screen` does it

| Was | What it did | Now |
| --- | --- | --- |
| `Dom.left_outside` | off screen where the clipping boxes leave nothing in the window | the walk ends at the window, the last box that clips |
| `Dom.widened_by_clipper`, `Dom.sides_given` | a box of no size that a clipping box gives one side | the strip of 1 pixel, `ax_tree.cc:1066-1083` |
| `Dom.cut_at_edge`'s own walk | a box of one side that a clipping box gives the other | the same strip; `cutAtEdge` is the walk's second answer |
| `is_offscreen`'s `focusable` point | a point is off screen wherever it stands | `ax_tree.cc:1110-1138` |
| `cut_off.py` | a module of its own | `cut_off`, behind `off_screen_at_stop` |
| a frame's boxes set against the browser's window | a box in a frame was compared in the frame's coordinates with the page's window | composed out of each frame, `browser_accessibility.cc:869-903/871-905` |

A node the focus cannot reach is still judged by its own box against the window (`page_dom.is_offscreen`). NVDA says `off screen` of a stop alone, and these states only tell whether the page moved between two trees.

## Stays

| Case | Stands for |
| --- | --- |
| above or left of the window, not pinned, counts as inside | `element.cc:9048/9232`: the browser scrolls a focused element into view |
| a side of no size at the window's very edge is given none | `ax_tree.cc:1066-1083` against a window whose width holds its scroll bar, which the snapshot does not give |
| `carriedAway` | the page's handlers run before NVDA+Tab (`globalCommands.py:2966`) |
| `scrolledTo` | `element.cc:9048/9232`, seen by the page |
| `targetOutside` | NVDA's own move to the next element (`browseMode.py:2121`), which the browser does not scroll to |
| `outsideWindow` | `ax_tree.cc:995-1143` seen by the page where no tree is of that moment |
| `cutOff`, `cutAtEdge` | `ax_tree.cc:1058-1100` |
| `stays_clipped`, `shut_in` | `ax_tree.cc:1058-1100`: a scroll of the page moves nothing into a box that clips it |
| `arrived_off_screen` | `ax_tree.cc:995-1143` of an element no tree had before the move |
| `in_a_frame_left_off_screen`, `scrolls_into_view_in_its_frame` | `browser_accessibility.cc:869-903/871-905`: frames are composed |
| `view_moved`, `came_on_screen`, `stood_still`, `seen_on_screen`, `waits_for_scroll` | `element.cc:9048/9232` and `globalCommands.py:2966`: which tree holds the state at NVDA+Tab |
| `right_of_the_window` | `element.cc:9048/9232` scrolls no window sideways here |
| `is_point` | `ax_tree.cc:1110-1138` |

The **when** cases are inferences from trees and page notes. No source function says which of Foresay's trees is of NVDA+Tab, so they stay as approximations, and `rules.md` names the row for them.
