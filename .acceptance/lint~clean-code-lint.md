# `middleware` is linted with every recommended rule of @hey-proxie/clean-code-lint

What a tool can mend is mended. What is left is counted for each file and rule in `middleware/eslint-suppressions.json`: a report above its count fails the lint, and so does a count that is too high.

The last step of the block adds one `any` to a file and expects the lint to fail.

Acceptance:

```bash
set -euo pipefail
cd middleware
pnpm run build
pnpm run lint
pnpm run typecheck
pnpm exec rstest run src/ci-shape.test.ts src/typescript-toolchain.test.ts src/lists-as-nvda.test.ts src/corpus-open.test.ts src/format.test.ts test-setup/private-tmp.test.ts
probe=src/zz-lint-probe.ts
trap 'rm -f "$probe"' EXIT
echo 'export const probe: any = 1;' > "$probe"
if pnpm exec eslint "$probe"; then echo "the lint let an any through"; exit 1; fi
```
