# A11-956, step 2: a placeholder the page removed at the focus is not said

A field typed into at once is told from a tree read before the first key, which can be a tree read before the focus. Where the browser's tree at the focus (`focusTree`) holds the same field, empty and with no placeholder, the placeholder is now left out. The block runs the pure tests. The two tests of the spoken words need NVDA 2026.3's source and run in CI's `runtime-nvda` job.

Acceptance:
```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_956_placeholder_at_focus.py' -k APlaceholderTakenAwayAtTheFocus -k LeftAsItWas -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_791_typed_after_focus.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_866_state_words.py' -v
```
