# A11-775: the gate holds the sample suite's own tests, types and lint

`.github/workflows/ci.yml` gains a `sample-suite` job (in `gate.needs`) that runs the `field` project; `middleware/tsconfig.json` includes `sample-suite/**/*.ts` and `middleware/eslint.config.mjs` no longer ignores it. Test: `middleware/src/ci-shape.test.ts`.

no-release: CI and test-only change; the package is private and nothing published changes.

Acceptance:
```bash
set -euo pipefail
grep -q "sample-suite" .github/workflows/ci.yml
cd middleware
pnpm install --frozen-lockfile
pnpm run typecheck
pnpm run lint
pnpm test
pnpm exec playwright install chromium
pnpm run test:sample-suite
```
