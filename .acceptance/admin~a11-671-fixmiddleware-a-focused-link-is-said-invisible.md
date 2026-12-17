# A11-671: the focus chain survives a closed menu; the focused-`invisible` rule was tried and dropped; the empty-edit placeholder has no name-based rule

A state change of the focus chain no longer raises `KeyError` when the new read of the tree has dropped a node of it (a closed menu's link). The `invisible` rule for the focus was dropped by the keep rule, and the placeholder rule of the plan was falsified by a fleet job: notes only.

Acceptance:
```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_focus_invisible.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_tab_stop_words.py' -v
```
