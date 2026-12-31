# No key of NVDA's Control+Home reaches the page of the walk (A11-1189)

The walk keeps the bare `Control` of NVDA's `Control+Home` from the page, so a `keydown` listener of `{once: true}` is still there for the Tab. The test needs Node, Chromium, Playwright and NVDA's source, and
skips without them.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1189_moment_of_the_focus.py' && python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1113_as_the_boxes.py'
```
