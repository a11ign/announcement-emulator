# A11-1040: nameless radio buttons are a group, and a dialog's buffer has no address

Native radio buttons with no `name` are given their position in their group, by form, tree scope, type and name, as Chromium does it. The buffer of a dialog has an empty address, as NVDA reads it, so no link in it is `same page`. The readings of the two exam pages are in `middleware/results/dev-loop/a11-1040/closing.md`; they need the agents host and are not run here.

The block runs the rules' tests on made-up nodes and snapshots. The one test that boots NVDA skips without NVDA's source.

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1040_radios_and_dialog_links.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_axtree.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_modal_at_load.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_935_focused_dialog.py' -v
```
