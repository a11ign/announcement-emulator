# A11-1186: an editor that holds a button

Page 18149, fleet round `frozen-pages-1920x1080-nvda-2026-3-2`, builds 159.0.8154.6 and 160.0.8195.19. Both builds miss at the same places. Page words stay on the host (ADR 0047), so a place is named by channel and unit.

## Causes

* **E (plain-text editor).** Foresay gave a node its children only where its editing was rich. Chromium does it for a *non-atomic text field root*: an ARIA text field, or the root of what is editable, whatever it allows
  (`ax_object.cc:1272/1331` sets `kNonAtomicTextFieldRoot`; `IsARIATextField` `ax_object.cc:3457` at 160; `IsEditableRoot` `ax_node_object.cc:5183/5205`; `ax_node_data.cc:853` at 160 `IsAtomicTextField`; `ax_node.cc:2421/2427` `IsLeaf`).
  Both of the page's editors are `contenteditable="plaintext-only"`, so each was one piece of text without its button, where NVDA walks the embedded objects (`ia2TextMozilla.py:356` `_getText`).
* **N (button named by what it does not draw).** A leaf whose name comes from `aria-label`, a related element or a title has no text content (`AXComputedNodeData::ComputeTextContentUTF8`, `ax_computed_node_data.cc:460/460`),
  so NVDA says such a button in a field by its role alone. Foresay said its drawn text.

## Places

| Place | Editor | Cause | Fixed in |
|---|---|---|---|
| field 0 | first | E and N | `axtree.py`, `standin.py` |
| stops 77 | first | E and N | `axtree.py`, `standin.py` |
| formFields 9 | first | E | `axtree.py`, `standin.py` |
| formFields 10 | first | E | `axtree.py`, `standin.py` |
| formFields 61 | first | E | `axtree.py`, `standin.py` |
| formFields 62 | first | E (the list did not hold the editor's button) | `axtree.py`, `standin.py` |
| stops 85 | second | E | `axtree.py`, `standin.py` |
| formFields 2 | second | E | `axtree.py`, `standin.py` |
| formFields 3 | second | E | `axtree.py`, `standin.py` |
| formFields 63 | second | E | `axtree.py`, `standin.py` |
| formFields 64 | second | E (the list did not hold the editor's button) | `axtree.py`, `standin.py` |

## After the change

A recorded reading of 18149 with the change (`dev_loop.sh --only 18149 --record`), scored by `measure.py` against the fleet records the owner's last full pass used (`main`'s committed round holds two captures of 18149 with status 500,
so `dev_loop.sh` itself says `no fleet reading`). Both builds, 416 rows each: before 394 agreed and 22 missed (11 per build); after 413 agreed and 3 missed. No agreed unit is lost. The guard pages gained no miss, and the lists
read 479 of 479 on both builds, as before.

Three places still differ, on both builds. The ticket's Decision of 2026-12-31 accepts them, and gives the comma its own ticket:

| Place | What differs | What is known |
|---|---|---|
| field 0, stops 77 | NVDA's phrase ends in one comma more | Cause not found. The line holds a `<br>` after the text, so the likely source is an empty string NVDA logs for it, which `predictor/nvda.py phrase` drops. Ruled out: a white-space placeholder (the field has none, the one case `phrase` keeps an empty string for). A made page with the same nesting and a `<br>` gives no comma, and was not read by the fleet. Next: compare NVDA's speech sequence for the caret line with what `phrase` drops |
| stops 85 | Foresay's first line ends one word later | The line's end is where the browser wrapped it: the reading's inline text boxes end after that word, and the fleet's Edge ends the line before it. Font and layout of the host, not a rule of NVDA or Chromium |

## Not checked against the fleet

An ARIA textbox with no `contenteditable` that holds a button is, by the same rule, read with the button, and its focus speech holds the object replacement character (NVDA's `IA2TextTextInfo` over Chromium's hypertext). No fleet page of
the recorded set has one; only the made page `sample-suite/pages/a11-1186` exercises it.

## Row for rules.md

Replace the `field-value` row with:

```
| field-value | form fields | A field's value or content is said, and its placeholder where it is empty, as the field has them when NVDA reads it (`core.py:1036`); the content of a non-atomic text field root (an ARIA text field, or the root of what is editable, plain text too) is its children, and a leaf named by what it does not draw has no text | `gecko.cpp:1284`, `speech.py:2276`, `ia2TextMozilla.py:356` | `win.cc:1979/1979`, `node_object.cc:4644/4665`, `ax_object.cc:1272/1331`, `ax_computed_node_data.cc:460/460` | approximates | NVDA's code runs over the value, selection, placeholder, read-only, required and invalid marks, and a range's and a select's value, that the page noted at NVDA's moment, where the tree was read before it or after the test typed; the selection is the note's there whether or not the value changed, as the focus puts back the one an earlier Tab made (`ax_node_object.cc:6975/6994` `OnNativeFocusAction`, A11-1113: the measure's walk focuses its field and never clicks it) (`middleware/runtime/predictor/control_note.py` `as_noted`); `invalid` is Blink's (`AXNodeObject::GetInvalidState`: `aria-invalid`, else the control's own check, not held against an empty required text field). A string over 200 characters, and what the page's other elements say of the typing, are the tree's | 0 |
```
