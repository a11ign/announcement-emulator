# One `off screen` rule (A11-1048, step 2 of 2)

Foresay's `off screen` for a focused control is now Chromium's walk (`ax_tree.cc:995-1143`) in `middleware/runtime/predictor/off_screen.py`. The commands fail where a generated page differs from what Chromium's own tree says (it needs Playwright's Chromium), where another module decides from the tree's `offscreen`, `clippedBy` or a focus note, or on a row of the table without a source location.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1030_off_screen.py' \
  && python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1039_cut_off.py' \
  && ! git grep -nE "(get\(|\[)'(offscreen|clippedBy|carriedAway|outsideWindow|targetOutside|cutOff|cutAtEdge|scrolledTo)'\]?\)?" -- 'middleware/runtime/predictor/*.py' ':!middleware/runtime/predictor/off_screen.py' \
  && python3 -B middleware/results/dev-loop/a11-1048/check_rules.py
```
