# A11-805: compare a list whose fleet sweep stopped on `budget` with the walk the fleet made

A list whose fleet sweep ended `budget` is compared with a sweep Foresay makes under the fleet's recorded step plan (`AE_SWEEP_PLANS`), and stays in the figure; with no such sweep it is kept out as `unfinished-sweep` and printed beside the figure. A record with no step plan, and a run with no plans file, are as before.

Acceptance:
```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_measure.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_sweep_plans.py'
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_sweep_under_a_plan.py'
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_sweep_from_the_end.py'
(cd middleware && pnpm exec rstest run src/format.test.ts)
! grep -rn '192\.168\.\|capture-host' middleware/results/dev-loop/a11-805
```
