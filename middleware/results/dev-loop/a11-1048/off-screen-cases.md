# The special cases of `off screen`, in one module (A11-1048, step 2)

The rule that decides `off screen` is in `middleware/runtime/predictor/off_screen.py`, whose head states it; the boxes and `clippedBy` it is asked of are filled in by `page_dom.py` and `axtree.py`. It has two parts. **What** Chromium calls off screen is `ax_tree.cc:995-1143`, which Foresay approximates over the DOM's boxes. **When** NVDA reads it is at NVDA+Tab (`source/globalCommands.py:2966`, `states.py:62`), after the scroll on focus (`element.cc:9048/9232`), and Foresay reads its trees at other times.

No special case was removed but `cut_off.py` as a module of its own. Short file names are [rules.md](../../../docs/rules.md)'s; `element.cc` is `third_party/blink/renderer/core/dom/element.cc`.

## What: the boxes of one tree

| Case | Stands for |
| --- | --- |
| `is_offscreen` | `ax_tree.cc:1066-1100`, against the window alone, for a node the focus cannot reach |
| `element_off_screen`, `left_outside` | `ax_tree.cc:1029-1100` |
| `widened_by_clipper`, `sides_given`, `cut_at_edge` | `ax_tree.cc:1066-1083` |
| `shown_by_children` | `ax_tree.cc:1006-1022` |
| `is_point_box` | `ax_tree.cc:1110-1138` |

## When: which tree NVDA+Tab saw

| Case | Stands for |
| --- | --- |
| `cut_off` | `ax_tree.cc:1058-1100` |
| `carriedAway` | the page's handlers run before NVDA+Tab (`globalCommands.py:2966`) |
| `scrolledTo` | `element.cc:9048/9232`, seen by the page |
| `targetOutside` | NVDA's own move to the next element (`browseMode.py:2121`), which the browser does not scroll to |
| `outsideWindow` | `ax_tree.cc:995-1143` seen by the page where no tree is of that moment |
| `stays_clipped`, `shut_in` | `ax_tree.cc:1058-1100`: a scroll of the page moves nothing into a box that clips it |
| `arrived_off_screen` | `ax_tree.cc:995-1143` of an element no tree had before the move |
| `in_a_frame_left_off_screen`, `scrolls_into_view_in_its_frame` | `browser_accessibility.cc:869-903/871-905` |
| `view_moved`, `came_on_screen`, `stood_still`, `seen_on_screen`, `waits_for_scroll` | `element.cc:9048/9232` and `globalCommands.py:2966` |
| `right_of_the_window` | `element.cc:9048/9232` scrolls no window sideways here |
| `is_point` | `ax_tree.cc:1110-1138` |

The **when** cases are inferences from trees and page notes. No source function says which of Foresay's trees is of NVDA+Tab.

## Tried and not kept: the walk in full

A full copy of `ax_tree.cc:995-1143` over the DOM's boxes (the strips, children's boxes, composed frames) replaced the **what** cases and agreed with Chromium on the generated pages. A new reading of 24 pages, main and that branch side by side, showed units that agreed on main and missed with it, so it was not kept: the plan's pass is none. The pages that lost units, and the units lost on 160 / 159 in the recorded second reading:

| Port | 160.0.8195.19 | 159.0.8154.6 |
| --- | --- | --- |
| 18117 | 1 | 1 |
| 18506 | 0 | 1 |
| 18539 | 1 | 1 |
| 18540 | 2 | 1 |
| 18608 | 1 | 1 |
| 18633 | 1 | 1 |

18144 lost one unit on 159 in the first reading and none in the second. The **when** cases were written against the approximation's answers, so the walk can replace it only together with them. Where the approximation parts from Chromium is named in `test_a11_1030_off_screen.py` (`NOT_YET_THE_RULE`).
