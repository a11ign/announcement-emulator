# A11-764 step 2: a home's timers of a second or more can be frozen

`frozen_pages.py set-timers <snapshots> frozen|live` writes `timers` into each snapshot's index, and the server puts a script first in each HTML page's head that stops `setTimeout` and `setInterval` of 1,000 ms or more from running, for both sides alike.

no-release: the agreement tooling only; nothing of the published package changes.

Acceptance:
```bash
set -euo pipefail
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_frozen_pages.py' -k Timers -k timers
grep -q 'set-timers' middleware/results/frozen-pages/README.md
```
