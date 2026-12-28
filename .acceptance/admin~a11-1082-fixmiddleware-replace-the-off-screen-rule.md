# `off screen` is measured from the boxes Chromium's accessibility tree holds (A11-1082)

The two tests that need Chromium ask its own answer about generated pages. They skip where node, playwright or the browser is missing.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1082_off_screen.py' && python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1030_off_screen.py'
```
