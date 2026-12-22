# A11-841: a tree read after a key with no focus node raises no error and no focus event

A key that leaves the focus nowhere (`focusIx` -1, or a node cut from the tree) no longer raises `KeyError`: no focus event is predicted, and the focus chain's nodes that the new tree still holds are pointed at it.

The first command runs anywhere. The second is the proof of the change: the sweep of a tree with no focus node records no error and lists the same form fields. It needs NVDA's source and the emulator's virtualenv (`setup.sh`, or `EMU_DOWNLOADS`), and without them it skips and says so.

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_probe_caret.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_841_no_focus_node.py' -v
```
