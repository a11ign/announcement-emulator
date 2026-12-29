# A field is told as it was when NVDA read it (A11-1110, step 1 of 2)

The page notes a field's own properties at the focus and with its reading, and one rule says whether the note or the tree tells each (`predictor/control_note.py`). `before_typing` and `without_removed_placeholder` go.

The tests of the words over the generated page need NVDA's source and a Chromium: they skip without them.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1110_typed.py' && python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_791_typed_after_focus.py' && python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_956_placeholder_at_focus.py'
```
