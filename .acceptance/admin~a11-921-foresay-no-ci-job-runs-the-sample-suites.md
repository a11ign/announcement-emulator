# A11-921: the gate runs the sample suite's `fixtures` project

`test:sample-suite`, which the gate's `sample-suite` job runs, was `--project=field` alone, so nothing that blocks a merge ran the tests of the corpus walk and its settle step. It now runs `field` and `fixtures` with the plain config, and `ci-shape.test.ts` holds the script to exactly those two projects.

The command needs Node, pnpm and a Chromium that Playwright installs; no fleet, no NVDA source. It breaks the settle step in a copy of the suite and leaves the checkout alone.

Acceptance:

```bash
set -euo pipefail
cd middleware
pnpm run lint
pnpm run typecheck
pnpm test
pnpm exec playwright install chromium
pnpm run test:sample-suite
# a broken settle step is caught: the copy sits beside the suite, so that it finds the same Playwright
broken="$(mktemp -d ./sample-suite-broken.XXXXXX)"
trap 'rm -rf "${broken:?}"' EXIT
cp -R sample-suite/. "$broken/"
sed 's/^  let steps = 0;$/  return 0;/' sample-suite/tests/corpus/settle.ts > "$broken/tests/corpus/settle.ts"
if cmp -s sample-suite/tests/corpus/settle.ts "$broken/tests/corpus/settle.ts"; then echo "the breakage changed nothing"; exit 1; fi
if (cd "$broken" && ../node_modules/.bin/playwright test --config playwright.plain.config.ts --project=fixtures --reporter=line settle.spec) > "$broken/run.log" 2>&1; then echo "a broken settle step passed"; exit 1; fi
grep -q "the scroll pass draws a page that renders on scroll" "$broken/run.log"
```
