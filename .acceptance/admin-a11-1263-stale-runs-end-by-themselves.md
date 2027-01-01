# Runs nobody waits for end by themselves (A11-1263, step 1 of 3)

- A rebuilt merge-queue entry ends its old `ci` run: the concurrency group is the merge commit's message, which stays the same over rebuilds.
- `end-stale-runs.yml` ends the queue runs of entries that left, and the unfinished `ci`, `middleware-spike` and `release-dry-run` runs of pull requests that merged or closed.
- When in doubt it ends nothing: a failed or partial read, and a run younger than two minutes.

Acceptance:

```bash
cd middleware && pnpm exec rstest run src/end-stale-runs.test.ts src/ci-shape.test.ts
```
