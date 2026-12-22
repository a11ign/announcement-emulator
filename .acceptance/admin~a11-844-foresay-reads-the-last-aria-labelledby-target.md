# A11-844: a control's label is the first aria-labelledby target NVDA can reach

`Builder._index` (`emu/standin.py`) took the last target of `labelledByIx` as the label, where NVDA's `getLabelInfo` takes the first. It now takes the first that is in the tree and is not the control itself.

A menu grafted at focus (`middleware/runtime/focus_tree.py`) also kept its relations numbered as the focus tree numbered them; they now name the nodes' places in the new tree.

The tests need no browser and no NVDA.

Acceptance:

```bash
python3 -m unittest discover -s emu/gatefixes -t emu/gatefixes -p 'test_label_*.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_focus_tree.py' -k relation_between -v
```
