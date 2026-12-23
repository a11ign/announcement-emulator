# A11-865, step 2 of 4: the corpus walk reads a page in the state the fleet read it

Before the walk, the page is calmed as the fleet's worker calms it, and one Escape is dispatched inside it, none while a modal dialog is open. The development pages' counts before and after are in `middleware/results/dev-loop/a11-865/step-2.md`.

The first command needs Playwright's Chromium; neither needs the NVDA source or the fleet.

Acceptance:

```bash
cd middleware/sample-suite && ../node_modules/.bin/playwright test --config playwright.plain.config.ts --project=fixtures as-captured && cd ../..
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_*_walk.py'
```
