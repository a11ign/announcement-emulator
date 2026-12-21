# A11-786: dev_loop.sh reads in shards by default, and a lease is no longer cut by the reader's own jobs

With `SHARDS` unset under `atomaut budget run`, each build is read in min(8, jobs) shards (never fewer than 1); `SHARDS=<n>` overrides it; the opening line of each build names the count. `budget_jobs` is lowered only by the board's answer of 0, not by what is free beside the reader's own lease. The round readers use the corrected count.

no-release: only the agreement harness (scripts and tests) changes.

Acceptance:
```bash
set -euo pipefail
for f in budget dev_loop run_round_readings run_round2_readings; do sh -n "middleware/agreement/$f.sh"; done
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_budget.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_dev_loop.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_run_round_readings.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_run_round2_readings.py'
test -f middleware/results/dev-loop/a11-786/shards-check.md
```
