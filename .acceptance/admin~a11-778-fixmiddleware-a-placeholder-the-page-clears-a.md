# A11-778: a placeholder the page clears a moment after the focus (dropped by the keep rule)

The change was tried and dropped (`middleware/results/dev-loop/pass-a11-778.md`). What lands: the fixture page and spec `placeholder-cleared-late`, the Chromium 160 recording of `empty-edit-placeholder.html`, `test_placeholder_replay.py` (pins what the runtime says today), the fleet job's per-delay NVDA words, and the README row.

no-release: no runtime or package code changes.

Acceptance:
```bash
set -euo pipefail
(cd middleware/runtime && python3 -m unittest test_placeholder_replay)
test -f middleware/results/dev-loop/pass-a11-778.md
grep -q '| A11-778 |' middleware/results/dev-loop/README.md
test -f middleware/sample-suite/pages/misses/placeholder-cleared-late.html
```
