Acceptance: a part of a label with `aria-live="off"` keeps `off` in the tree and is not the label's text, so the control's name is always reported; an `off` node is still no live region (A11-845).

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_845_live_off.py'
```
