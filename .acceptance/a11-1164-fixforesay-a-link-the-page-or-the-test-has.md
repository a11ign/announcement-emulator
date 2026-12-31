# A link the page or the test has followed is said as visited (A11-1164)

The runtime keeps, for each browser context, what the pages followed, and marks each tree from it (`middleware/runtime/visited_links.py`). The live test needs Chromium, Playwright and NVDA's source, and skips without them.

Not said as visited, as the ticket's Decisions of 2026-12-31 allow: a `target=_top` or `_parent` link seen from the same-site, other-origin frame that holds it; the middle addresses of a redirect chain of three or more; a frame's link after its top page changed origin within one site; and the links list for a frame of another site.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1164_visited_links.py' && python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1164_live.py'
```
