# A11-841: a tree read after a key with no focus node raises no error and no focus event

A key that leaves the focus nowhere (`focusIx` -1, or a node cut from the tree) no longer raises `KeyError`: no focus event is predicted, and the focus chain is pointed at the nodes the new tree still holds.

Acceptance: the sweep of a tree with no focus node records no error and lists the same form fields; the other cases of the new test hold. It needs the emulator's virtualenv and NVDA's source (`setup.sh`), and fails without them rather than skipping.

```bash
cd middleware/runtime && python3 -c 'import test_a11_841_no_focus_node as t, sys; sys.exit(0 if t.HAVE else 1)' && python3 -m unittest test_a11_841_no_focus_node test_probe_caret
```
