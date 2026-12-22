# A11-869: Foresay's sweep from the top reads the page's first element

A walk from the top reads the element the caret lands on, as the capture worker's does since A11-810. Under a step plan it does so only where the record's `head` says the fleet's walk did, so older records are walked as before.

Acceptance:

```bash
(cd middleware/runtime && python3 -m unittest test_sweep_under_a_plan test_sweep_from_the_end)
(cd middleware/agreement && python3 -m unittest test_sweep_plans test_replay_pass)
grep -q '25369 / 26059' middleware/results/dev-loop/a11-869/figure.md
! grep -rn '192\.168\.' middleware/results/dev-loop/a11-869
```
