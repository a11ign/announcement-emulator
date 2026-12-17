# A11-660: the Tab stops of focus-state.html say what NVDA says, pinned by replay

Both fixes tried (off screen for a box no scroll reaches; the selection and expanded state at the move) were dropped by the keep rule and are not in the runtime. The change adds the made-up page, its spec and recording, a replay test and the write-up.

Acceptance:
```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_focus_state.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_round3_tab_stops.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_focus_geometry.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_tab_stop_words.py' -v
```
