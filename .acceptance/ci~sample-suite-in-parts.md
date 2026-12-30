# The sample-suite job runs in four parts side by side

Its steps ran one after another for 18 to 19 minutes, the longest job a merge waits for. A matrix now runs them in four parts at once. No step is left out.

Acceptance:

```bash
cd middleware && pnpm exec rstest run src/ci-shape.test.ts --testNamePattern "exactly one part"
```

Mutation: misspell a step's part in ci.yml, and the test fails.
