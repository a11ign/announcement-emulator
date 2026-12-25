# A11-971, step 1 of 3: the corpus walk is laid out as the box's page was

`owner-9` cut 18135's labels earlier than NVDA did. The Linux corpus browser now shows its scrollbars and draws Helvetica, Arial and the generics with Liberation's widths. Loading a page again where the box did was built, read,
and taken back: it lost more units than it gained. Readings and causes are in `middleware/results/dev-loop/a11-971/step-1.md`.

Acceptance:
```bash
set -eu
(cd middleware && npx rstest run src/box-fonts.test.ts)
(cd middleware/sample-suite && npx playwright test --config playwright.plain.config.ts --project=fixtures tests/fixtures/a11-971-box-browser.spec.ts)
(cd middleware/agreement && python3 -m unittest test_large_walk test_structure_walk)
```
