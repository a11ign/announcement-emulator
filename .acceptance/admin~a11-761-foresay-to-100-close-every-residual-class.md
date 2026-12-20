# A11-761 step 1: exam 4 in the dev loop, and the baseline of the combined set

`dev_loop.sh` serves a round from its own snapshot home (`snapshots=<folder>` on its line of `rounds.txt`), `rounds.txt` reads exam 4 as a primary round, and `dev_loop.py figure` prints the development set, exam 4 and the two
together, with the `fleet-differs` and unfinished-sweep units counted beside each figure. `middleware/README.md` calls 92.8% the last held-out reading. `a11-761/pass-1.md` holds the baseline, read twice.

Acceptance:
```bash
set -euo pipefail
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_dev_loop.py'
grep -q '^results/production-exam-4 snapshots=production-exam-4$' middleware/results/dev-loop/rounds.txt
grep -q 'last held-out reading' middleware/README.md
grep -q '| A11-761 1 |' middleware/results/dev-loop/README.md
grep -q 'by set: development' middleware/results/dev-loop/a11-761/pass-1.md || grep -q '## The figure' middleware/results/dev-loop/a11-761/pass-1.md
```
