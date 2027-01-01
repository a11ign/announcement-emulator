# A history call makes its link visited after a key or a click (A11-1223)

The made pages are in `middleware/runtime/fixtures/a11-1223/`. Their test needs Chromium, Playwright and NVDA's source, and skips without them.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1223_visited_gesture.py'
```
