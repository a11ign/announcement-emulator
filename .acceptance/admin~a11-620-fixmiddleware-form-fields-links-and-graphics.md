# A11-620: lists the fleet's probe read with a control pressed open are set aside, and the figure is given both ways

`measure.py` reads a capture protocol 24 first capture's `interaction.stateChanges`: a press whose `after` says `expanded` and not `collapsed` sets the page's `formFields`, `graphics`, `links`, `lists` and `frames` aside under the kind `page-state` (the owner's decision in A11-620: the structure lists only; `stops`, `field` and `typed` stay compared). The page stays `comparable`. `agreement.txt`, `rates.json` (`pressedOpen`, `headlineWithPressedOpen`), `round.txt` and `round2_records.py bars` count the units for each reading and give the figure with and without them. The write-up of which side was wrong, with record ids, is `middleware/results/round-3-causes/a11-620-form-fields-links-graphics.md`.

Acceptance:
```bash
set -eu
python3 -I -m unittest discover -s middleware/agreement -t middleware/agreement
grep -q '  pressed   from round four (A11-620)' middleware/agreement/measure.py
grep -q '^## From round four: lists read while the fleet.s probe had a control pressed open' middleware/results/agreement/rule.md
test -s middleware/results/round-3-causes/a11-620-form-fields-links-graphics.md
git diff --quiet origin/main -- middleware/results/agreement-round-1 middleware/results/agreement-round-2 middleware/results/agreement-round-3
```
