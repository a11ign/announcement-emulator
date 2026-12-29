# A control's states, value and name are told as they were when NVDA read them (A11-1110, step 2 of 2)

The page notes a control's states, a range's and a select's value, its name candidates and its description at the focus and with its reading, and the one rule of step 1 says whether the note or the tree tells each (`predictor/control_note.py`).

The tests of the note in a real Chromium need Playwright, and the words over the generated pages need NVDA's source too: each skips without them.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1110_states.py' && python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1110_typed.py' && python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_866_state_words.py' && python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1008_name_at_focus.py'
```
