# A11-621: a unit the fleet's two captures disagree on is left out of the agreement figure, counted apart, and the figure is given both ways

`measure.py` gives a unit of the fleet's first capture that the order-preserving matching against the second capture does not agree the kind `fleet-differs`. It is in no figure and in no miss class; its `ok`, `predicted` and `class` are kept. `agreement.txt` prints the figure without these units (`all channels:`), the figure with them on the next line (which is the figure as it was before the rule), and the units by page and channel. `round.py` writes `fleetDiffers` and `headlineWithFleetDiffers` into each `rates.json` and prints both figures; `round2_records.py bars` reads the bar on the figure without them and prints the one with them beside it, and `causes` counts them apart. The rule is frozen in `measure.py`'s header and `results/agreement/rule.md`, which every round's freeze names, for round four. Rounds one to three keep their figures; nothing under `results/agreement-round-*/` changes.

The tests need NVDA's source (`setup.sh`); `test_measure.py` skips its measure tests without it and says so. `FleetDiffers` in `test_measure.py`, `test_round.py` and `test_round2_records.py` fail on the base. The re-score of round three's six readings is in the pull request body (the passive reports are not committed).

Acceptance:
```bash
set -eu
python3 -I -m unittest discover -s middleware/agreement -t middleware/agreement
grep -q '  fleet differs  from round four (A11-621)' middleware/agreement/measure.py
grep -q '^## From round four: units the fleet.s two captures disagree on' middleware/results/agreement/rule.md
git diff --quiet origin/main -- middleware/results/agreement-round-1 middleware/results/agreement-round-2 middleware/results/agreement-round-3
```
