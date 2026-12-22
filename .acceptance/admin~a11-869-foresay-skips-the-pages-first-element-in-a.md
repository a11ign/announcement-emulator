# A11-869: Foresay's sweep from the top reads the page's first element

A walk from the top reads the element the caret lands on, as the capture worker's does since A11-810. Under a step plan it does so only where the record's `head` says the fleet's walk did, so older records are walked as before.

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_sweep_under_a_plan.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_sweep_plans.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_replay_pass.py'
grep -q '25369 / 26059' middleware/results/dev-loop/a11-869/figure.md
test -z "$(grep -rn '192\.168\.' middleware/results/dev-loop/a11-869)"
```
