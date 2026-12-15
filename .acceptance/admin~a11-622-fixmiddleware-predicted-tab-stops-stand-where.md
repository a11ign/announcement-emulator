# A11-622 (step 2 of 2): the predicted Tab stops say the name and `off screen` of the focused element as NVDA does, and round 3's `unexplained, stops` class is re-scored

Two causes of round 3's 325 `unexplained, stops` units are the prediction's, and `predict.py` has a fix for each, with tests (`middleware/runtime/test_round3_tab_stops.py`, a recording of a made-up page, `fixtures/misses/devtools-round3-tab-stops.jsonl.gz`): a focusable list item the tree read without a name is told with the `axName` of its `focusin` (`name on focus`, 60), and a focused node that was off the screen before the move and after it, with nothing scrolled between, is told `off screen` (`off screen on focus`, 128). `lost focus move` (82) needs no code (read from a run on `main`, A11-619 and A11-623 ended its losses) and is told in `middleware/results/round-3-causes/a11-622-tab-stops.md`, which holds the re-score of the two Linux readings (`agreement/rescore_pages.py` prints it, `check_round3_tab_stops.sh` checks it); the two macOS readings were not re-scored (no macOS runner, then the CI budget), and the write-up says so.

Acceptance:
```bash
set -eu
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_rescore_pages.py'
sh middleware/agreement/check_round3_tab_stops.sh      # prints the Linux re-score, or says that it skipped where the passive reports are not on the host
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_tab_stop_causes.py'
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_pure.py'
# with the emulator's virtualenv and NVDA's source (setup.sh), the recording's replay and the golden records are asserted too:
"${EMU_DOWNLOADS:-$HOME/spikes/announcement-emulator-5661}/q2/venv/bin/python" -I -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_round3_tab_stops.py'
"${EMU_DOWNLOADS:-$HOME/spikes/announcement-emulator-5661}/q2/venv/bin/python" -I -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_main.py'
```
