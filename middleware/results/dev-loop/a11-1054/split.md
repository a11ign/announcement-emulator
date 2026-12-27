# A11-1054: one Tab press is one stop

## The split by cause

The `stop-order` units of owner-12 and exam 8, with A11-1029's, have seven causes, and most are not about order. Units are named by port, list and place, never by the pages' words.

| Cause | Units | State |
|---|---|---|
| **A. A focus that is not where a Tab press ended is counted as a stop** | 19142 `stops` 11 (exam 8, both builds); 18180 `stops` 0 (both builds); 18151 `stops` 0 (159 only) | fixed here |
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

`runtime/predictor/keys.py` `passed_focus_moves` is the fourth part. It marks a focus move passed on within a press, or made before the first Tab, and `src/format.ts` gives its speech record the cause `passed-focus`, which `agreement/measure.py` does not count. Outside agreement mode nothing changes.

## Real Chromium

Small generated pages, the runtime's own page listener, one Tab each (Playwright's Chromium, 2026-12-27):

| Page | Focus moves heard, ms after the Tab | Marked passed |
|---|---|---|
| a group that calls `focus()` in its `focus` handler | the radio button only (2) | none |
| the same, two deep | the radio button only (2) | none |
| `focus()` from a `setTimeout` of 20 ms | the group (2), the radio button (22) | the group |
| `focus()` in a `focusin` handler | the group (1), the radio button (1) | the group |
| `focus()` on load, then Tab | the field (before the Tab), the link (1) | the field |

A focus passed on inside a `focusin` handler has the same millisecond as the one it went to, which is why a mark says `sameMs`.

## What the rule cannot tell

The page tells no click. A click, or a script's focus move, that comes within 1.5 s (`LATE_FOCUS_MS`) of a Tab with no key between is taken for the press's own. The measure's walk presses Escape twice before it clicks its field.

## Before and after

