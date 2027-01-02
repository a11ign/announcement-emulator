# Runs nobody waits for end by themselves, and the queue's two slowest jobs take under 10 minutes (A11-1263, step 2 of 3)

- A rebuilt merge-queue entry ends its old `ci` run: the concurrency group is the merge commit's message, which stays the same over rebuilds.
- `end-stale-runs.yml` ends the queue runs of entries that left, and the unfinished `ci`, `middleware-spike` and `release-dry-run` runs of pull requests that merged or closed. When in doubt it ends nothing.
- In the merge queue `python` runs in two shards, `sample-suite` runs its tests on 3 workers and its two 5-minute memory tests in different parts, and each of these jobs has 10 minutes.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_side_by_side.py'
cd middleware && pnpm exec rstest run src/end-stale-runs.test.ts src/ci-shape.test.ts
```
