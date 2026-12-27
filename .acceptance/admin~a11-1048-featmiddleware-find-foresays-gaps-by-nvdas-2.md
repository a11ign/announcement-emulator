# `off screen` is decided in one module (A11-1048, step 2 of 2)

The rule that decides `off screen` is now in `middleware/runtime/predictor/off_screen.py`, with each case's source line. The commands fail where a generated page differs from what Chromium's own tree says other than in the places the test names (it needs Playwright's Chromium), where another module of the predictor reads the tree's `offscreen`, `clippedBy` or one of the focus notes the grep names (`tabs.py` turns the page's `nextOutside` into `targetOutside`, and asks the rule), or on a row of the table without a source location.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1030_off_screen.py' \
  && python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1039_cut_off.py' \
  && ! git grep -nE "(get\(|\[)'(offscreen|clippedBy|carriedAway|outsideWindow|targetOutside|cutOff|cutAtEdge|scrolledTo)'\]?\)?" -- 'middleware/runtime/predictor/*.py' ':!middleware/runtime/predictor/off_screen.py' \
  && python3 -B middleware/results/dev-loop/a11-1048/check_rules.py
```
