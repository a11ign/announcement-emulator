# The decision, the map and the baseline before Foresay gets a session (A11-1206, step 1 of 4)

Commits the architecture decision and the dependency map, holds the package's public surface against committed files, and adds `suite-reports.mjs` to compare what two sample-suite runs attached. Nothing that ships changes.

Acceptance:

```bash
node --test middleware/src/public-surface.test.ts middleware/agreement/suite-reports.test.ts
```
