# A11-609: form fields and links missing from the prediction: which side is wrong, per page, and the prediction's cause fixed

The cause is named per page in `middleware/results/round-2-causes/a11-609-form-fields-and-links.md`: most of the units are page state (the fleet's probe pressed controls open; ocw.mit.edu's results load as NVDA scrolls), and one cause is the prediction's, a page that draws a widget after its state went quiet (canada.ca). A page whose tree lists something else after its `load` was swept is now swept again once (`late`), the measure reads that sweep from round three, and the report says so.

Each new test of `test_form_fields_links.py` that is about the fix, and the ones of `test_measure.py` and `format.test.ts` about `late`, fail on the base; the ones about a page that does not change, a change that lists nothing new, a dialog that hides the page and another document pass there too.

Acceptance:
```bash
set -eu
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_*.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_*.py'
cd middleware
pnpm install --frozen-lockfile
pnpm run typecheck
pnpm run lint
pnpm test
```
