# A11-764 pass 1: the corpus project's default window is the fleet's

The `corpus` project's default viewport is 1904 x 1041. `a11-764/pass-1.md` has the two readings.

no-release: the sample suite's config and the agreement notes only; nothing of the published package changes.

Acceptance:
```bash
set -euo pipefail
grep -q 'width: 1904, height: 1041' middleware/sample-suite/base.config.ts
test -f middleware/sample-suite/tests/fixtures/window.spec.ts
grep -q '| A11-764 1 |' middleware/results/dev-loop/README.md
```
