# The test's walk types into the field NVDA's edit-field key lands on, past a dialog (A11-1157)

NVDA 2026.3.2 renders no children of a dialog or an application inside a document, so its edit-field key passes over a field in one. The walk of the agreement tests (`sample-suite/tests/corpus/field.ts`) now passes over the same fields: those in an element whose first `role` is `dialog`, `alertdialog` or `application`, and those in a `<dialog>` with no role. Only the tests change, nothing that ships.

Acceptance:

```bash
cd middleware/sample-suite && node ../node_modules/@playwright/test/cli.js test --config playwright.plain.config.ts --project=field a11-1157 a11-1009 --reporter=line
```
