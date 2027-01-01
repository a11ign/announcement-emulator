# The seams between core and the Playwright files are in place, with nothing moved

The files that will leave for `@a11ign/foresay-playwright` use core through `core.ts` and `@a11ign/foresay/integration` alone, and nothing core reaches is one of them. `doctor` is in two parts and prints what it printed. A report's values are the ones the code gave before this change.

Acceptance:

```bash
cd middleware && pnpm run build && pnpm exec rstest run src/session/core.test.ts src/public-surface.test.ts src/core-package.test.ts src/doctor.test.ts src/playwright-doctor.test.ts src/wrapper.test.ts
```
