# The packed package works with no Playwright (A11-1207, step 3 of 3)

`@playwright/test` is an optional peer, `foresay test` without it says what to install, `core-check/core-check.sh` installs the packed tarball in an empty project and reads a page by keys, the job `core-only` holds that in the gate, and the standalone quick start is documented. `core-check/core-check.sh` needs a lean bundle built from the network, so it is run by `core-only` and not here.

Acceptance:

```bash
node --test middleware/src/cli.test.ts middleware/src/package-files.test.ts middleware/src/ci-shape.test.ts middleware/src/public-surface.test.ts middleware/src/user-docs.test.ts middleware/src/open/open.test.ts middleware/src/core-package.test.ts
```
