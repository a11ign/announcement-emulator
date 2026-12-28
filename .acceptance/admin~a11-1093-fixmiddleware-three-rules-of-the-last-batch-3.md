# A11-1093, step 3 of 3: where the first Tab lands, and the words of the stop NVDA's own Tab reached

After Control+Home NVDA's Tab focuses the next node itself. Foresay told that stop from whichever tree was newest when it answered, which could be one the browser's later Tab had already reached: a field's text then `selected`, or a description said. It now tells it from a tree in which the browser has not reached the element. The pages are `middleware/sample-suite/pages/a11-1093/first-stop/`, and the words are the fleet NVDA 2026.3.2's.

The box also presses Escape before Control+Home (capture worker 0.30.7), which leaves the focus mode that a field focused on load turned on. Foresay now runs NVDA's own script for it, and the measure's walk presses it. The pages are `middleware/sample-suite/pages/a11-1093/escape/`.

The fleet captures and the readings need the agents host and are not part of the block.

Acceptance:

```bash
EMU_DOWNLOADS="$HOME/spikes/announcement-emulator-a11-832" python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1093_first_stop.py'
EMU_DOWNLOADS="$HOME/spikes/announcement-emulator-a11-832" python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_focus_state.py'
EMU_DOWNLOADS="$HOME/spikes/announcement-emulator-a11-832" python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1084_corpus_start.py'
```
