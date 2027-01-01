# A11-1235: the corpus walk resizes the page to the window the box reads it in

A fleet record names the window a page was opened in (1896x988). The box then resizes it to 1912x948 before NVDA reads anything, and the corpus walk now does the same. The readings are in `middleware/results/dev-loop/a11-1235/closing.md`; they need the compute server and are not run here.

The first block holds the resize against made pages, with the page's clock held and not. The second holds the table of windows against the committed records, and the corpus project's default.

Acceptance:

```bash
env -C middleware/sample-suite ../node_modules/.bin/playwright test --config playwright.plain.config.ts --project=field --project=fixtures field/a11-1235 fixtures/as-captured fixtures/window --output=/tmp/a11-1235-acceptance
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_a11_1235_reading_window.py' -v
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_large_walk.py' -v
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_structure_walk.py' -v
```
