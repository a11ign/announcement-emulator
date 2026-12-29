# Foresay can say why it said a phrase (A11-1137, step 1 of 3)

`AE_HISTORY=<folder>` makes the runtime write each phrase's history (`middleware/results/dev-loop/history.md`). Without it nothing of the package is imported.

`test_a11_1137_history.py` replays the four generated pages' recordings of `fixtures/a11-1137` and compares each history with the one the live run wrote; it needs NVDA's source. `test_a11_1137_live.py` makes recording and history anew in a real Chromium, so it needs Playwright too. Each skips without what it needs. `EMU_DOWNLOADS`, where unset, names the agents host's folder with the pinned NVDA.

Acceptance:

```bash
env EMU_DOWNLOADS="${EMU_DOWNLOADS:-$HOME/spikes/announcement-emulator-a11-832}" python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1137_history.py' && env EMU_DOWNLOADS="${EMU_DOWNLOADS:-$HOME/spikes/announcement-emulator-a11-832}" python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1137_live.py'
```
