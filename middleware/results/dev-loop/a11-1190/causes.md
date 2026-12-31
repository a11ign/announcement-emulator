# A11-1190: the landmark or `clickable` that NVDA says on entering, in the list jumps

Read on 31 December 2026 on `agents`, Chromium 159.0.8154.6 and 160.0.8195.19: the saved pages, the recordings of the last full pass and the measured side's kept captures. No page text is here (ADR 0047).

## 18538, `links` 39 to 42 and 46: `clickable`

Two things, in this order.

### A tree read while the page loaded was taken for NVDA's buffer (fixed, rule `clickable`)

* One whole read asks the accessibility tree, the DOM snapshot and then the page's state in one round trip (`middleware/runtime/page_raw.py` `fetch`). The page runs on between those commands. `docLoaded` came from the state, asked last.
* In the recorded session of 160, the read that was first marked loaded was asked for before `pageshow` had been heard (its `why` has `readystatechange` alone; the next read's has `loadComplete` and `pageshow`). So its trees were very likely of a loading page.
* `keep_read_actions` then kept that read's missing `click` as what NVDA's buffer holds. Chromium sends nothing for an added listener (`content/browser/accessibility/browser_accessibility_manager_win.cc`, `DEFAULT_ACTION_VERB_CHANGED` unused).
* The rule: NVDA builds its buffer of a loaded document (`source/virtualBuffers/__init__.py:613`, NVDA 2026.3.2). Chromium sets `complete` and fires `load` and the accessibility load-complete in one call (`third_party/blink/renderer/core/dom/document.cc`, `Document::CheckCompletedInternal`: `:4529` and `:4532` in 159, `:4543` and `:4546` in 160). A tree asked for once `document.readyState` reads `complete` is of the loaded document; one asked for before is not.
* The fix asks `document.readyState` ahead of the trees. Trees held from a loading page are also read whole again once it reads `complete` (`middleware/runtime/incremental.py` `reason`): an incremental read asks no listener again, and would have marked them loaded.

### The page's listeners arrive after `load` (not fixed: the page's own timing)

* The listeners on the card wrappers are added by a third-party analytics script of the page, after `load` has ended: 500 to 900 ms after `loadEventEnd` in ten loads of the saved page with 159 and 160, and 70 to 240 ms in three loads with 161.
* The measured side's worker has NVDA build its buffer 3.4 to 5.5 s after `pageLoaded` (21 kept captures), so NVDA has the listeners. Foresay reads the loaded page at `loadComplete`, and has them only when that read ends after the script has run.
* No rule of NVDA's or Chromium's decides which comes first, so none was written for it. It is the case of 19602 (A11-1171, step 2). A reading can therefore agree here or not.

## 18120 and 18124, `links` 0 and `formFields` 0: `content info landmark` (the owner's change)

* The measured read-through ends with the footer's last text and then a blank line: in 20 of 20 kept captures of each page.
* A walk backwards begins with Control+End. With the blank line the caret is past the footer, so the first jump back enters the footer and NVDA says the landmark. A jump does not reach what the caret is on as a new element (`nvdaHelper/vbufBase/storage.cpp:973`, `findNodeByAttributes`). In Foresay's trees the footer holds the last text of the page, so the caret is in it.
* This is the pattern of 18166 `formFields` 0 (A11-1185), whose Decisions give the end of a page to the owner's change. Nothing was changed for it here.
* Not known: which node of the measured browser makes the blank line.

## Readings

Compute server, 31 December 2026: `main` `24c8d303` (`a11-1190-base3`) and the change `88a12885` (`a11-1190-final3`), one reading of each. The second pair of columns is Foresay's lists of those readings aligned with our own reader's units of the last full pass (`fleet_text_1`); that alignment is not the measure, and leaves the same units of 18120 and 18124 `links` 46 to 53 unmatched on both sides, which the measure and the last full pass agree on.

| Page | Build | Server's count, before → after | Aligned with our reader, before → after |
| --- | --- | --- | --- |
| 18538 | 160 | 160 → 165 of 165 | 89 → 94 of 97 |
| 18538 | 159 | 165 → 165 of 165 | 94 → 94 of 97 |
| 18120 | each | 142 → 142 of 144 | 79 → 79 of 89 |
| 18124 | each | 142 → 142 of 144 | 79 → 79 of 89 |

No unit that agreed was lost. The guard pages 18663, 18710, 18141, 18653 and 18173 agree in every unit before and after, and the reading's own guard pages gained no miss. 18538 agreed in 159 without the change: it depends on the page's timing, as above, so one reading does not show that it will agree every time.

## Row for rules.md

In the `clickable` row of `middleware/docs/rules.md`, pasted by this ticket with the rows of A11-1186 (`field-value`), A11-1188 (`link-words`) and A11-1189 (`stop-order`).
