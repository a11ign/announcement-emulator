# Foresay is released at most once a day, from the commit the night's checks passed on (A11-1263, step 3 of 3)

- `release.yml` runs once a night and not on a merge. It runs the spike and the rehearsal of a release on one commit, and releases that commit only where both passed.
- `middleware-spike.yml` and `release-dry-run.yml` have no schedule of their own: `release.yml` calls them.
- A night's run that got no macOS runner is rerun as before, and never once a later night's run exists.

Acceptance:

```bash
cd middleware && pnpm exec rstest run src/ci-shape.test.ts src/release-workflow.test.ts src/rerun-no-runner.test.ts
```
