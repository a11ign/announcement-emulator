# The test page's moving field never comes back to a place

The field that a click must never catch slid there and back. Two frames either side of a turn have it at one place, and Playwright's click takes that for a field at rest. It now slides one way, once, for longer than any test here.

Acceptance:

```bash
cd middleware/sample-suite && npx playwright test --config playwright.plain.config.ts --project=field reach-field
```
