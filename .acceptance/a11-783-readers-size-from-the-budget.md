# A11-783: the dev loop and the round readers take their worker count from the budget

Under `atomaut budget run` (`$ATOMAUT_BUDGET_JOBS`, `$ATOMAUT_BUDGET_MEMORY`), `dev_loop.sh`, `run_round_readings.sh` and `run_round2_readings.sh` take their workers from `atomaut budget --json`, asked again before each batch or run
(`budget.sh`), never past the lease the run holds. Outside it nothing changes: the dev loop's own pick, and the sample suite's default of 2 for the round readers. A caller's `WORKERS` has the last word.

no-release: the agreement harness only; nothing of the published package changes.

Acceptance:
```bash
sh -n middleware/agreement/budget.sh middleware/agreement/dev_loop.sh middleware/agreement/run_round_readings.sh middleware/agreement/run_round2_readings.sh
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_*.py'
```
