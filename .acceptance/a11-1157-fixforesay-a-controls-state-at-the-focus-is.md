# A control's state at the focus is noted after the page's own focus handlers have run (A11-1157)

The page notes a focused control a second time (`at-focus`), at the end of the second frame after the focus, and the focus announcement takes that note where it has come before the move is told. Expected words are the fleet's NVDA over the generated page `middleware/sample-suite/pages/a11-1157/opened.html` (`middleware/runtime/fixtures/a11-1157/nvda.json`, job `fj-20261230T174557Z-25088f`).

The tests of the page script need Playwright and a Chromium, and the words over the generated page need NVDA's source too: each skips without them.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1157_at_the_focus.py' && python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1142_after_the_turn.py' && python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1110_states.py'
```
