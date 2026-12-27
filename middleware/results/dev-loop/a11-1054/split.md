# A11-1054: one Tab press is one stop

## The split by cause

The `stop-order` units of owner-12 and exam 8, with A11-1029's, have seven causes, and most are not about order. Units are named by port, list and place, never by the pages' words.

| Cause | Units | State |
|---|---|---|
| **A. A focus that is not where a Tab press ended is counted as a stop** | 19142 `stops` 11 (exam 8, both builds); 18180 `stops` 0 (both builds); 18151 `stops` 0 (159 only) | 19142 fixed here; 18180 and 18151 no longer miss on `main` |
| B. Page state, a clock or a carousel | 18606 12, 18634 22, 18685 74, 18170 13 | not order; no rule in the source |
| C. Heading or list level kept by NVDA from the capture before | 18160 24, 19071 `stops` 8 | A11-1037's |
| D. Fixed since the pass was read | 18657 137-139 (A11-1028), 18139 37 (A11-1039) | agree |
| E. The page draws itself again in mid-walk | 18112 6 | the page's own timing |
| F. A nameless button is not in Foresay's tree | 18679 38 | open: the tree, not order |
| G. A role word (`section` or `pane`) | 19048 41 | not order |

A11-1029's other units: 18170's six were excluded there; 18630 `field` 0 is where the edit-field key starts from in our own walk; 18514 `landmarks` 0 is unexplained and is no Tab stop.

## The rule, from the source

1. Tab moves the focus to the next focusable element: `FocusController::AdvanceFocus` (`third_party/blink/renderer/core/page/focus_controller.cc:2109` at 159, `:2124` at 160).
2. In browse mode, where the caret has left the focus, NVDA's `_tabOverride` focuses from the caret (`source/browseMode.py:2121`). Foresay runs that already (`runtime/predictor/tabs.py`), unchanged here.
3. A page's script may move the focus on. NVDA passes on the newest focus event of a pump (`source/IAccessibleHandler/__init__.py`, `pumpAll`).
4. The fleet presses Tab, then NVDA+Tab, and records that one phrase. So a stop is where the focus rests, one for each press.

`runtime/predictor/keys.py` `passed_focus_moves` is the fourth part. In the top document, within one press, a focus the page passes on within 20 ms is no stop, and `src/format.ts` gives its speech record the cause `passed-focus`, which `agreement/measure.py` does not count. Outside agreement mode nothing changes.

## What was tried and measured worse

The plan's wider rule (any focus moved on within 1.5 s of the Tab, and every focus before the first Tab) was scored first, on the same recordings: 13 units lost over the two builds, none gained.

* A frame's focus events say no document, and were dated a few ms before the top document's `keydown` of the same press (18116, 18606).
* A script's move 135 ms after a Tab (18115): the boxes recorded the element the Tab reached.
* Taking the focus before the first Tab out of the walk moved where the measure cuts the first lap (18133, 18150, 18515, 18536, 18659), and it fixed no unit.

## Real Chromium

The runtime's own page listener, one Tab each (Playwright's Chromium, 2026-12-27):

| Page | Focus moves heard, ms after the Tab | Marked passed |
|---|---|---|
| a group that calls `focus()` in its `focus` handler | the radio button only (2) | none needed |
| the same, two deep | the radio button only (2) | none needed |
| `focus()` from a `setTimeout` of 20 ms | the group (2), the radio button (22) | the group |
| `focus()` in a `focusin` handler | the group (1), the radio button (1) | the group |
| 19142's saved page, 16 Tabs | 16 and one more | one: at Tab 12 a group, passed on 7 ms later |

The first four were probed under the wider rule; the narrow rule's marks of the same shapes are held by `runtime/test_a11_1054_one_stop_a_tab.py`.

## Before and after

One reading of 26 pages of owner-12 in both builds (2026-12-27, recordings kept), scored twice from identical records: without the marks, and with them. The 26 are every page where the wider rule fired over owner-12's recordings, and 18142; the narrow rule fires only within those.

| Page | 160 agreed, before and after | 159 agreed, before and after | Marks |
|---|---|---|---|
| 18115 | 302/302, 302/302 | 302/302, 302/302 | one in each build |
| 18654 | 105/105, 105/105 | 105/105, 105/105 | one in each build |
| 18142 (guard) | 139/139, 139/139 | 139/139, 139/139 | none |
| the other 23 | no unit differs | no unit differs | none |

No agreed unit is lost and none is gained. 18149 has no fleet reading and is not scored.

19142 (exam 8, a seen page) kept no recording. Its report has the group at 7940 ms and the radio button at 7941 ms in build 160 (8485 and 8486 in 159), where the boxes have the radio button alone. It was not scored again, and exam 8's published figure does not change.
