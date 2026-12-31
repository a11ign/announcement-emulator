# A node's click action is Chromium's, not DOMSnapshot's (A11-1171, step 1 of 2)

Foresay says `clickable` of an `<object>`, an `<embed>` or editable content only where the page listens on it, not of a disabled element, and of a range or an `<a>` with a role of its own that the page listens on.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1171_click_action.py'
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_axtree.py'
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_incremental.py'
```
