# A11-761 pass 4: the Tabs of a burst are told in order

`cdp.py` kept a page event's own time only within a second of the receipt, and dated the others by the receipt. A busy runtime received the first Tabs of a walk late and dated them after the Tabs that followed them, which the predictor's sort of its events then told first. The tolerance is ten seconds (a moved page clock is hours or years away). `a11-761/pass-4.md` has the raw records, the two readings and what is left.

Acceptance:
```bash
set -euo pipefail
grep -q 'PAGE_CLOCK_TOLERANCE_MS = 10_000' middleware/runtime/cdp.py
python3 -m unittest discover -s middleware/runtime -p 'test_event_time.py'
grep -q '| A11-761 4 |' middleware/results/dev-loop/README.md
test -f middleware/results/dev-loop/a11-761/pass-4.md
```
