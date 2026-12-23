# A11-891: Foresay speaks a role="alert" as NVDA 2026.3.2 does

The runtime runs NVDA's own `event_alert` on each alert that is new to a page's tree, and tells an alert the page saw appear where no tree was read to show it. Counts and what Chromium's source says: `middleware/results/dev-loop/a11-891/alerts.md`.

The tests that replay a recording need NVDA 2026.3.2's source and the emulator's virtualenv (`EMU_DOWNLOADS`); without them they skip.

Acceptance:
```bash
set -eu
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_891_alerts.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_replay.py' -v
```
