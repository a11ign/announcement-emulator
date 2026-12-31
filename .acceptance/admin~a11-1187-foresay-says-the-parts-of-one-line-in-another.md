The measure's corpus walk loads a page again where its Tabs left it, as the box does, and only there. The runtime test drives Foresay over small made pages: the field's name with no label, an empty label, a label and an aria-label, the order of `current` in a list, and the walk of a page whose focus moves a form's labels. It needs a browser and the NVDA 2026.3.2 files (`EMU_DOWNLOADS`), and skips without them. The sample-suite test needs Linux and fails without the change.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1187_order_of_a_line.py'
(cd middleware/sample-suite && npx playwright test --config playwright.plain.config.ts tests/field/a11-1187-left-the-page.spec.ts)
```
