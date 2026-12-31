# A link the page or the test has followed is said as visited (A11-1164)

The runtime keeps, for each browser context, what the pages followed, and marks each tree from it (`middleware/runtime/visited_links.py`). The live test needs Chromium, Playwright and NVDA's source, and skips without them.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1164_visited_links.py' && python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1164_live.py'
```
