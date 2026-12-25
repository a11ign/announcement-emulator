# A test skipped before it started is not held to speech

The macOS `demo` job failed on every pull request since #324, with all its tests passed: `a11-971-box-browser.spec.ts` is skipped as a group outside Linux, so its two tests run no fixture and have no attachments.

`check-report.mjs` counts such a test and prints the count. A test that ran and has no speech fails as before.

Acceptance:

```bash
pnpm --dir middleware exec rstest run src/check-report.test.ts
```
