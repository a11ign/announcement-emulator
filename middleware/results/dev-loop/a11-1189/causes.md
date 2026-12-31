# A11-1189: what Foresay told wrongly at the moment a control took the focus

The places have different causes. One is fixed here (18654), two agree on `main` in this ticket's reading, and three are still different.

NVDA below is our own reader's capture (the units table of the owner's last full pass, Foresay at `34b691a8`). "Now" is a reading on the compute server of `main` `0d64fb81` (`a11-1189-base2`) and of the change `4d53eee7` (`a11-1189-change`), both builds.

**The server scores against other captures.** Its NVDA captures of these pages are older (22 December), taken by guidepup, not by our own reader. At 18151 and 18660 they say what Foresay says and our own reader's don't, and at 18654 they have no dialog stop. So the server's counts can't show these places. They were compared by aligning Foresay's words from the server's reports with our own reader's stops on this host; that alignment is not the measure.

The ticket's Decision (2026-12-31) says 18151, 18166 and 18660 need not agree, and that their causes need not be found on this ticket.

| Place | On `main` now | With the change |
|---|---|---|
| 18654 stops 1 | dialog stop missing | agrees |
| 18135 stops 134 | agrees | agrees |
| 18139 stops 18 | agrees | agrees |
| 18151 field 0 | differs | differs |
| 18166 stops 11 | differs | differs |
| 18660 stops 12 | differs | differs |

## 18654 stops 1: fixed

The page's cookie script waits for one key: `document.addEventListener('keydown', …, {once: true})`, which on a Tab prevents it and focuses the consent dialog. Any key uses the listener up. The walk's `Control+Home` kept `Home` from the page but let the bare `Control` through, so the listener was gone before the first Tab it could act on.

NVDA's commands send no key to the page: `source/inputCore.py` `emulateGesture` (2026.3.2) runs the command's script, and our reader sends a `Control` only before an `Enter` that activates. guidepup sends a bare `Control` before every action, which is why its captures have no dialog either (`two_readers.explain 18654 stops 1`: our reader says the dialog in 34 of 34 captures, guidepup in 0 of 24).

Fix: `middleware/sample-suite/tests/corpus/start.ts` keeps `Control` from the page with `Home`. Made page: `middleware/sample-suite/pages/a11-1189/once-on-any-key.html`.

With it Foresay also records a focus on the dialog's Close button that the page passed on (`passed-focus`). The measure counts no stop for it (`predictor/keys.py` `passed_focus_moves`); a user's run says it. Our reader says only the dialog.

## 18135 stops 134: agrees on main

NVDA says `10 of 20`. The owner's pass said `10 of 10`; the server's reading of `main` says `10 of 20`. The page appends ten more articles when the tenth is reached, and in the recording of that pass the stop was told from the tree read before they came. NVDA asks the position live, when asked (`source/NVDAObjects/IAccessible/__init__.py:1782-1802` `groupPosition`, cache emptied at `source/core.py:1036`). It depends on timing: one reading does not show it can't come back.

## 18139 stops 18: agrees on main

NVDA says `expanded`, the owner's pass said `collapsed` (the ticket's text has the two the other way round). This reading of `main` says `expanded` at that stop. In the older recording every tree and the page's note said `collapsed`; why was not found. `rules.md` already notes that this unit varies.

## 18151 field 0: differs, cause not found

NVDA says `required, parser`; Foresay `required, selected parser`. Known: Chromium puts a field's selection back when it is focused again (`ax_node_object.cc:6975/6994` `OnNativeFocusAction`), the walk has reached this field by Tab before, and Foresay says `selected` only at the later arrivals. The 22 December captures say `selected parser`, as Foresay does. Ruled out: the bare `Control` (no change with the fix). Not tested: what differs between the two readers' walks up to this field.

## 18166 stops 11: differs, cause not found

After the "Account" button NVDA's next Tabs reach a drawer's close button, then the document. Foresay's go straight to the cart link: the drawer never opens in its browser. Ruled out: the bare `Control` (no change with the fix). Not tested: what on the page opens the drawer in the fleet's browser. Stop 12 follows from it, and the two fleet captures differ there.

## 18660 stops 12: differs, cause not found

The stop is a frame's document. NVDA says `read only, blank`; Foresay adds `off screen`. NVDA+Tab keeps the off screen state (`source/globalCommands.py:2948-2966`, `source/controlTypes/processAndLabelStates.py:62-67`), so NVDA would say it if the fleet's Chromium reported it. Foresay judges it from the tree, where Chromium scrolls a frame's document to nothing (`focus_controller.cc:2269-2299`). The 22 December captures say `off screen`, as Foresay does. Why the newer captures don't was not determined.

## Row for rules.md

Replace the `stop-order` row with:

```
| stop-order | stops | Tab goes to the next focusable element in the browser's order; in browse mode, from NVDA's caret where the caret has left the focus; `Escape` leaves a focus mode that the focus turned on and NVDA keeps the key, while in browse mode, in a focus mode turned on by hand and on a menu's item it sends it on | `browseMode.py:2121`, `browseMode.py:771` | `third_party/blink/renderer/core/page/focus_controller.cc:2109/2124` | approximates | The test's own Tab moves the real browser; NVDA's move from the caret is redone over two trees (`middleware/runtime/predictor/tabs.py` `tab_from_the_caret`), from the top after `Control+Home` (`note_caret_to_top`, A11-1084), and with `followNvdaFocus` the test's focus goes where NVDA's does (`middleware/runtime/tab_hold.py`). The first Tab after `Control+Home` is NVDA's: the caret is not where the focus put it, so `script_tab` focuses the element itself and sends no key (`browseMode.py:2121-2174`), and `keyboardHandler.py:411` traps its `keyup`; the measure's walk keeps both from the page and lets the browser move the focus, and takes back the selection the browser's Tab made in an `input`, which `setFocus()` does not make (`start.ts`, A11-1113; a selection the page itself had set in that field goes too). Where the page's `focus` handler moves the focus on from that element, NVDA says where it rests alone, and so does Foresay (`page_script.py` `passedOn`, `tabs.py` `tab_override`, A11-1113). The keys NVDA keeps are kept from a capture listener the page put on `window` too: the walk's listener is added before the page's first script (`holdKeysFromThePage`, A11-1113; 92 of the 220 development pages add such a listener for `keydown` or `keyup`, 29 Dec 2026). Two approximations there: where that stop is in a frame the frame's page hears the `keyup`, and on a page with nothing to tab to NVDA would send the key on where the walk keeps it. The stop NVDA's `setFocus()` makes takes no selection or description from the browser's later Tab: Chromium's focus action restores a field's selection where a Tab selects its text (`ax_node_object.cc` `OnNativeFocusAction`, A11-1093). A description a page adds on any focus is not said there with the option off; in the measure only, not in what Foresay says (agreement mode), a focus passed on before the fleet asks NVDA+Tab is no stop (`middleware/runtime/predictor/keys.py` `passed_focus_moves`); it marked one focus in each build on 18115 and on 18654, and six over the two builds on 18182, with no change to their agreement. `Escape` runs NVDA's `script_disablePassThrough` over the document at the key (`tabs.py` `note_escape`, A11-1093). Foresay observes keys and cannot withhold one, so a page under test hears an `Escape` that NVDA keeps; the measure's walk keeps it from the page itself (`middleware/sample-suite/tests/corpus/start.ts`). The walk keeps the bare `Control` of its `Control+Home` from the page too: NVDA runs a command's script and sends no key of it (`inputCore.py` `emulateGesture`), so a page's `keydown` listener of `{once: true}` is still there for the Tab it waits for (A11-1189, 18654's consent dialog). `NVDA+Space`, which turns focus mode on by hand, is not a key Foresay models | 12 / 12 / 3 / 3 |
```
