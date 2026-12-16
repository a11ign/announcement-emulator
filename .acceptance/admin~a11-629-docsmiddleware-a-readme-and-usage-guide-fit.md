# A11-629: a README and usage guide for a developer new to Foresay

`middleware/README.md` (the npm page) is rewritten for a user, `middleware/docs/usage.md` is the reference, and what concerns building and releasing moved to `middleware/docs/maintainers.md`. `src/user-docs.test.ts` holds the two user pages and the npm
summary to the wording rules, their links and `supported-versions.json`. Three faults the work found are fixed with their tests: a report on Linux arm64 showed the figure measured on x64, `doctor` did not say so, and `foresay test --config=<file>` ran
without the middleware. Nothing is published: `private` stays `true`. No fleet and no published package is needed.

Acceptance:
```bash
set -eu
cd middleware
pnpm install --frozen-lockfile
pnpm test -- src/user-docs.test.ts src/package-files.test.ts src/supported.test.ts src/doctor.test.ts src/cli.test.ts
test "$(node -p 'require("./package.json").private')" = true
if grep -nE 'A11-[0-9]+|chairman|\bADR\b' README.md docs/usage.md; then exit 1; fi
cd ..
python3 -m unittest discover -s middleware/bundle -t middleware/bundle -p 'test_check_no_extension.py'
```
