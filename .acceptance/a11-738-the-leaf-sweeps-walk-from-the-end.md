# A11-738: the leaf sweeps walk from the document's end, as the fleet's protocol 32 does

The middleware's heading, form field, graphic and link sweeps press `Control+End`, walk backwards once and follow with the `tail`, `fromTop` or `fromHere` walk of the fleet's `sweep-walk-plan.ts`; the q3 tools keep the old walk. The sweeper's record carries `walks` (the capture's sweep-mark fields). `dev_loop.sh` takes `SHARDS=<n>` (pages dealt into n one-worker runs, side by side) and up to 8 workers. One recorded pass of the dev set: 85.9% -> 97.2% (160), 97.5% (159); the note is `middleware/results/dev-loop/a11-738/pass-1.md`.

Acceptance:
```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_sweep_from_the_end.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_dev_loop.py'
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_*.py'
```
