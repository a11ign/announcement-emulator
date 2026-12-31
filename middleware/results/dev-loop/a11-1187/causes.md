# A11-1187: two places where Foresay says the parts of one line in another order than NVDA

NVDA 2026.3.2 `source/`; Chromium lines are of 160.0.8195.19 (159.0.8154.6 in brackets). Neither place is a rule of the order of speech: in both, the two readers read the page in different states.

## 18102, `lists` 2: which list item is current. Content that changes with time; not in scope.

* Order: NVDA says `current` on entering a field, before that field's text (`speech/speech.py:2543`, `out.extend(isCurrentSequence)` after the role, the states and the count of items; `:2579-2580` for a field already entered). Foresay has the same order.
* Cause: the pagination of a slideshow carries `aria-current` on its first item from the load, and moves it to the second at 12.66 s with no key pressed. NVDA, which reads later, says that the second item is current. Foresay's list is from the first load sweep (tree at about 4.5 s), where the first item is.
* Shown: the same recording's later load sweep (`pass-final`, `batches/pages-002`, sweep record 6) has the parts in NVDA's order. A made page with a fixed `aria-current` on the second item gives NVDA's order (`middleware/runtime/test_a11_1187_order_of_a_line.py`).

## 18710, `field` 0: which field the typing reached. The measure's walk did not load the page again as the box does; fixed.

* Order: with a label, NVDA says the name before the role and the states (`speech/speech.py:2534-2540`); an empty field's placeholder is said after them (`speech/speech.py:908-911`). Foresay has both.
* Chromium: a `label for` takes the first element in tree order with that id (`html_label_element.cc:86`). A field with a label that is empty is named nothing, and its placeholder does not stand in (`ax_node_object.cc:7439-7459` [7415-7435]); a field with no label is named by its placeholder (`ax_node_object.cc:7628` [7604]).
* The page: a button's focus adds a second copy of a form, with the same ids, earlier in the document. The footer's field loses its empty label to the copy and is then named by its placeholder. Both readers say that at the Tab stop, and both are right.
* The box: its walk left the page, so it brought the window forward and loaded the page again before Escape and typing (screenreader-worker `src/capture-probes.ts` `takeKeyboardBack`, `:904-923` at 93221e1, A11-882). On the new page the label is the footer field's again, so NVDA says `edit, focused, required, <placeholder>, blank`, and Foresay, on the page as its Tabs left it, said `<placeholder>, edit, focused, required, blank`.
* The measure's corpus walk kept the page as its Tabs left it. It now loads it again where a Tab within the fleet's 150 left the page (`document.hasFocus()` is false), on Linux, as the other second load is.

Known limit: the box decides by how its own walk ended. A box walk that ended another way (stalled, silent, a cycle of words) before it left the page did not reload, where the measure's walk, which goes on, does.

## Replays

`dev_loop.sh --only 18102,18710`, main at 20d086a1 against this change, the same on 159.0.8154.6 and 160.0.8195.19: 18102 186 of 187 units both sides; 18710 279 of 282 before, 280 after (`field` 0 now agrees; the other two are stops of kind `history`, A11-1188's).

## Row for rules.md

No row's text changes: nothing in Foresay's rules changed. The fix is to what the measure does, and its commits carry `Rule: field-value` (the row of the field reading it corrects).
