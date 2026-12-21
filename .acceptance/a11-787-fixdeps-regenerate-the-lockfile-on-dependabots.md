# A11-787: regenerate the lockfile on Dependabot's #195 so CI can install it

`middleware/pnpm-lock.yaml` now matches `middleware/package.json` after the group's four updates, so `pnpm install --frozen-lockfile` in `middleware/` succeeds where it failed with ERR_PNPM_OUTDATED_LOCKFILE.

Acceptance:
```bash
set -euo pipefail
cd middleware
pnpm install --frozen-lockfile
pnpm exec dependabot-config --check --root ..
pnpm run build
pnpm run lint
pnpm run typecheck
pnpm test
pnpm exec playwright install chromium
pnpm run test:sample-suite
```
