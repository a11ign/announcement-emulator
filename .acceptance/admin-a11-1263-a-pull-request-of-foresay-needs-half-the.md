# A pull request runs what its change reaches, the merge queue runs everything (A11-1263)

- `middleware/ci-plan/reach.py` says which heavy groups a pull request's change can affect. What cannot be told runs everything, and so does a merge-queue entry.
- `runtime-nvda` takes in `benchmark-quick` and `core-only`, `gate` takes in `keep-lists`, the browser tests wait for the quick checks and run in three shards.
- `gate` accepts a skipped browser job only on a pull request that does not reach it, or a draft.
- `middleware/ci-plan/figures.py` counts a pull request's GitHub jobs and job-minutes.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/ci-plan -t middleware/ci-plan -p 'test_*.py'
cd middleware && pnpm exec rstest run src/ci-shape.test.ts src/wait-for-trace.test.ts
```
