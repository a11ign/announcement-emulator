# A11-622 (step 1 of 2): every Tab-stop miss of round 3 has a named cause, and each cause is the fleet's or the prediction's

Round 3 counts 325 `unexplained, stops` units and 153 `no counterpart, stops` (A11-612). `middleware/agreement/tab_stop_causes.py` now names each of the 478 with one cause of its closed list, with rows for round 3's pages (`Row.round` is 3; a row never reads another round's pages), and a new cause, `name on focus`. Round 2's printed tables are unchanged byte for byte (`test_tab_stop_causes.Committed`). The write-up `middleware/results/round-3-causes/a11-622-tab-stops.md` says whose each cause is and what shows it, and holds the tables the script prints (held by a test). No runtime code changes: every fix the evidence asks for is in `predict.py`, which A11-623 holds, so it is step 2's.

Acceptance:
```bash
set -eu
python3 middleware/agreement/tab_stop_causes.py middleware/results/agreement-round-3 | head -3
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_tab_stop_causes.py'
```
