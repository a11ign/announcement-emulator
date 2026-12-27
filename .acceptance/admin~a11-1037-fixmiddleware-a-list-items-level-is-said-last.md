# A11-1037: what had said level 1 before the scored stop

The four pages' boxes say a list item's level last because their NVDA had already said it: the worker's `focusContext` probe in the same capture (18506, 18514, 18662), or 18101 read earlier in the same NVDA (18160). Foresay's prediction is right and does not change. The answer is in `middleware/results/dev-loop/a11-1037/`.

The block runs the check's own test, then makes the table again from the raw captures of the three fleet jobs (the fetches only read). It passes when it ends `12 as expected, 0 not`.

Acceptance:

```bash
python3 -m unittest discover -s middleware/results/dev-loop/a11-1037 -t middleware/results/dev-loop/a11-1037
bash -c 'set -e; J="$(mktemp -d)"; for j in fj-20261222T130235Z-32be47 fj-20261222T130755Z-01fa9a fj-20261222T130756Z-20bb62; do fleet job fetch "$j" --to "$J"; done; python3 -I middleware/results/dev-loop/a11-1037/level_history.py "$J"'
```
