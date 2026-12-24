# An emoji counts two, and the focus inside a closed shadow root is told

Read on 2026-12-24 in both Chromium builds, before (pass owner-4) and after: 18688 gains a landmark, 18604 a link and 18134 a Tab stop. None of the three lost a unit, and no guard page gained a miss.

The tests of the first two fixes need NVDA's source: the `runtime-nvda` job runs them, and here they skip without it.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_focus_trees.py' && python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_pure.py'
```
