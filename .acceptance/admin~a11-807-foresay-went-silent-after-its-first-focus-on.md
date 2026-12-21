# A11-807 (step 1 of 2): a nearly silent test says so, and the saved readings are listed

A test that pressed keys the runtime never heard (`unheard`), or whose page's focus moves were heard and almost none predicted or lost (`untold`), still passes and now says so: a `WARNING` line under `test:` in the text attachment, `nearlySilent` in the JSON, a `nearly-silent` annotation (not a flag), `nearlySilentTests` in `run.json`, and a count in the run's last line and the terminal. The runtime counts the keys and focus moves of each page as they arrive (`heard`, in the drain's totals and in no record), and the reporter sets them against the key presses of the test's own Playwright steps. `agreement/silent_readings.py` lists page readings with many stops and few utterances in saved reports, and `results/dev-loop/a11-807/survey.md` has what it found (22 of 14,515, 18626 the only one of exam 5).

Step 2 (reproduce, find the cause, fix it or report it did not reproduce) is not in this change.

Acceptance:
```bash
set -euo pipefail
cd middleware
pnpm exec rstest run src/silence.test.ts src/reporter.test.ts
cd ..
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_heard_events.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_silent_readings.py'
test -s middleware/results/dev-loop/a11-807/survey.md
```
