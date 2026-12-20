# A11-765 pass 1: each exam-4 snapshot's clock is its page's earliest fleet capturedAt

`frozen_pages.py set-clock-from-records` pins a snapshot's clock to the earliest `capturedAt` of its page's fleet records. `a11-765/pass-1.md` has the two readings.

no-release: the frozen-pages tool and the agreement notes only; nothing of the published package changes.

Acceptance:
```bash
set -euo pipefail
python3 middleware/agreement/frozen_pages.py set-clock-from-records --help > /dev/null
(cd middleware/agreement && python3 -m unittest test_frozen_pages.SetClockFromRecords)
grep -q '| A11-765 1 |' middleware/results/dev-loop/README.md
```
