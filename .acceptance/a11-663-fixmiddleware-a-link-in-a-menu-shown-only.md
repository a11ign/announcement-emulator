# A11-663: a link in a menu shown only while it has the focus is predicted

A `focusin` carries `focusTree`, the browser's subtree of the nearest list or menu and the nodes above it, taken as the focus arrived. Where no tree holds the element, the move is told from that part grafted into the tree in force at the move. The four links of `sample-suite/pages/misses/focus-within-menu.html` were lost (`no-node`) on `main` and are told now.

Acceptance:
```bash
cd middleware/runtime && python3 -m unittest test_focus_tree test_cdp test_lost_events test_focus_trees test_round3_tab_stops test_tab_stop_words
```
