# A11-625: a refused page event's error record is dated by the page's clock, so the event-time recording replays the same every time

The predictor refuses a page event whose time is not a number (`Predictor.refuse_event`, A11-619) and told it with an `error` record dated by `time.time()` at replay time. `fixtures/event-time/patched-date-now.jsonl.gz` has such events, so two replays of it differed in `t` (3 of the 114 replays of the `transcripts` check, and `record 2 differs in ['t']`). The record is now dated by `Predictor.page_time`: the latest time of a tree or an accepted event the predictor was given. The wall clock stays only for a predictor that has been given none.

`test_event_time.py` fails on the base (the five tests of the refusal's time: four on the stand-in predictor, one replaying the recording with two different wall clocks) and passes on the branch. The wall-clock fallback test passes on both, as the kept behaviour.

Acceptance:
```bash
set -eu
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_*.py'
# with the emulator's virtualenv and NVDA's source (setup.sh), the recording's replay is asserted too:
"${EMU_DOWNLOADS:-$HOME/spikes/announcement-emulator-5661}/q2/venv/bin/python" -I -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_event_time.py'
```
