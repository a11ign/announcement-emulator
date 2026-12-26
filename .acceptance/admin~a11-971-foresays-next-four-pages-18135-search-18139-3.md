# A11-971, step 3 of 3: what only follows a scroll opens no late sweep

Step 2's walk scrolls after the lists are read; a header that drops its menu then was listed again without it (18631, 18689).
Readings, the closing note and the known gap are in `middleware/results/dev-loop/a11-971/step-3.md`.

The block runs on a plain runner. The readings need the fleet's pages on `agents` and are not in it.

Acceptance:
```bash
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_971_scroll_is_no_late_load.py'
```
