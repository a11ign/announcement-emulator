# A11-779: a stop shown as it took the focus is not `invisible`

The page's `focusin` carries `shown` (visible and not under `aria-hidden`); `predict.py` `focused_on` drops `invisible` from the focused node alone when it is `true`. A `false`, `null` or absent field leaves the tree as read.

Acceptance:
```bash
cd middleware/runtime && python3 -m unittest test_a11_779_shown_on_focus test_cdp test_focus_invisible
```
