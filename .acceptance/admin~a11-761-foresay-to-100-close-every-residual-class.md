# A11-761 step 2: the lost focus moves read raw, and the walk's end

The corpus walk goes 10 Tabs past the fleet's 150 (`walk.ts` `START_MARGIN`), and `round2_records.lost_by_page` leaves out the walk's own start span. `a11-761/pass-2.md` holds the two readings.

Acceptance:
```bash
set -euo pipefail
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_round2_records.py'
grep -q 'export const MAX_STOPS = FLEET_CAP + START_MARGIN' middleware/sample-suite/tests/corpus/walk.ts
grep -q '| A11-761 2 |' middleware/results/dev-loop/README.md
test -f middleware/results/dev-loop/a11-761/pass-2.md
```
