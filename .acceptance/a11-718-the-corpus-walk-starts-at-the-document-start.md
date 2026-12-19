# A11-718: the corpus walk starts at the document start, as the fleet's does

The sample suite's corpus, structure and large walks start with `startAtDocumentStart` (`middleware/sample-suite/tests/corpus/start.ts`) instead of a bare blur. In Chromium a blur leaves the sequential focus navigation starting point where the focus was, so a page whose editor takes the focus on load (jsfiddle.net) was walked from inside the editor. A deliberate change of the measure (Owner, 2026-12-19). The record is `middleware/results/dev-loop/README.md` ("A11-718") and `pass-a11-718.md`.

Acceptance:
```bash
(cd middleware/sample-suite && npx playwright test --config playwright.plain.config.ts --project=field walk-start 2>&1 | tail -4)
(cd middleware/agreement && python3 -m unittest test_large_walk test_structure_walk 2>&1 | tail -3)
test -f middleware/results/dev-loop/pass-a11-718.md
grep -q "deliberate change of the measure" middleware/results/dev-loop/README.md
```
