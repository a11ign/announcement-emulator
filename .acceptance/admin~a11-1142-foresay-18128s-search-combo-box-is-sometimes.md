# A stop is not told from a tree that shows the page after the next key (A11-1142)

A tree stands against the page's note of a control only if it was begun after the note and shows the control while it still had its turn (`predictor/control_note.py` `shows_the_turn`; the turn ends at the first key or focus move after the `focusin`, `predictor/keys.py` `turn_ended`).

The pure tests need nothing. The words over the generated pages (`sample-suite/pages/a11-1142`) need Playwright and NVDA's source, and skip without them. `EMU_DOWNLOADS`, where unset, names the agents host's folder with the pinned NVDA.

Acceptance:

```bash
env EMU_DOWNLOADS="${EMU_DOWNLOADS:-$HOME/spikes/announcement-emulator-a11-832}" python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1142_after_the_turn.py' && python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1110_states.py' && python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1110_typed.py' && python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_866_state_words.py'
```
