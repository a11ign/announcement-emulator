# `explain` prints Foresay's history (A11-1137, step 3 of 3)

`python3 -m two_readers.explain <page> <channel> <number> --foresay <out dir>` (from `middleware/agreement`) adds, under each unit, what Foresay says there and the history of it, by `why.py`'s functions. A channel Foresay has no list for is printed as `missing`. Off by default. `why.py`'s text no longer fails on a calculated value such as `msaaState`.

`test_explain_foresay.py` stands in for the replay, except `OnARecordedPage`, which replays a generated page and needs NVDA's source and Node (it skips without NVDA). `EMU_DOWNLOADS`, where unset, names the agents host's folder with the pinned NVDA.

Acceptance:

```bash
env EMU_DOWNLOADS="${EMU_DOWNLOADS:-$HOME/spikes/announcement-emulator-a11-832}" python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_explain*.py'
env EMU_DOWNLOADS="${EMU_DOWNLOADS:-$HOME/spikes/announcement-emulator-a11-832}" python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_why.py'
```
