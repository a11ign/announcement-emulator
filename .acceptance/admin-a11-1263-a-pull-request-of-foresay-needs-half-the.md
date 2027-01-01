# The heavy checks run by night, not on every pull request (A11-1263)

- `middleware-spike.yml` runs on a pull request only for a change of a keep input, and then only `bundle` and `trace`.
- `release-dry-run.yml` already ran on a pull request only for the release files, and still does.
- A job of a scheduled run that fails prints the job and the pull requests merged since the last green night, which the board's ticket for the red workflow quotes.

Acceptance:

```bash
cd middleware && pnpm exec rstest run src/ci-shape.test.ts src/nightly-report.test.ts src/supported.test.ts src/release-workflow.test.ts src/wait-for-trace.test.ts
```
