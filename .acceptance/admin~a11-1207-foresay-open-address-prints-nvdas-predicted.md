# `foresay doctor` finds an installed browser, with or without Playwright (A11-1207, step 1 of 3)

Each command of `foresay` has a file under `src/commands/`. `src/browsers/` finds and checks an installed Chrome, Chromium or Edge, and `doctor` reports it, where there is no Playwright as a failure when none can be used.

Acceptance:

```bash
node --test middleware/src/browsers/browsers.test.ts middleware/src/doctor.test.ts middleware/src/cli.test.ts middleware/src/public-surface.test.ts
```
