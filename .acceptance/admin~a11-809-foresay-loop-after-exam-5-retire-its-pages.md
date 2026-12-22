# A11-809 step 2: what Foresay reads from the page

The text of a page holds the icon glyph a link's CSS draws rather than its alternative text, the selected value of a number field is read, and the bundle keeps NVDA's symbol names for every language. The `visited` rule of the plan is not landed, because the fleet's records contradict it.

Acceptance:

```bash
(cd middleware/runtime && python3 -m unittest test_a11_809_page_words test_a11_809_symbols test_incremental)
python3 -m unittest discover -s middleware/bundle -t middleware/bundle -p 'test_bundle.py'
! grep -q "state\['visited'\]" middleware/runtime/axtree.py
! grep -rn '192\.168\.' middleware/results/dev-loop/a11-809
```

`test_a11_809_symbols` needs NVDA's source and the emulator's virtualenv (`EMU_DOWNLOADS`), and is skipped without them.
