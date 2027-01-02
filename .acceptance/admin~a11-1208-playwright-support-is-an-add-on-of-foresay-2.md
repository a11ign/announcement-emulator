# The Playwright reporter runs on the public session

The reporter starts one worker session for each worker slot (`observeWorker`, over the same session as `expectBrowser`) in place of its own class for the runtime. A report's values are the ones the code gave before, and `records-<n>.json` holds the engine's own records in the order they came.

Acceptance:

```bash
cd middleware && pnpm exec rstest run src/session src/reporter.test.ts src/reporter-memory.test.ts src/reporter-session.test.ts src/public-surface.test.ts src/package-files.test.ts
```
