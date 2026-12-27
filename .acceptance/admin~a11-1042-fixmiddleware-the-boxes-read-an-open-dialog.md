# A11-1042: the dialog that is open when the page loads is what is read

A load is read from an `aria-modal` dialog that holds the focus, as from a focused dialog without `aria-modal`, and a key the test presses before the page goes quiet changes nothing. The page is still read where the focus in the dialog is in a field that takes typing: there the capture still sends its Escape. The readings of the three exam pages are in `middleware/results/dev-loop/a11-1042/closing.md`; they need the agents host and are not run here.

The block runs the rules' tests on made-up trees.

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1042_start_dialog.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_946_focused_modal.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_935_focused_dialog.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_modal_at_load.py' -v
```
