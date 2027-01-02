# A listener the page's load handlers start is in NVDA's buffer (A11-1283, step 1 of 5)

A tree read before the first one that came with the note of the page's `load` is taken for a loading page's, and the listener script no longer writes that note over.

The predictor's tests need NVDA's source, and the browser tests need Playwright's Chromium: CI's runtime jobs have both, and here a test without them skips.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1283_*.py'
```
