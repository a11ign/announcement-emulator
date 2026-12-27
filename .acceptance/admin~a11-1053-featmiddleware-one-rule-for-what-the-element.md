On Chromium 160 an image whose `alt` is white space only is in the tree again: the middleware launches the browser with `--disable-blink-features=AccessibilityWhitespaceOnlyAltIsEmpty`, so links, graphics, fields, headings, lists and landmarks are read as on the measured Edge. The 72 missed units on the element lists are split by cause in `middleware/results/dev-loop/a11-1053/causes.md`.

The NVDA lists test needs NVDA's source: it skips without `EMU_DOWNLOADS`, and CI's `runtime-nvda` job runs it.

Acceptance:
```bash
node --test middleware/src/launch.test.ts middleware/src/config.test.ts
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_deaf_loads.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1053*.py' -v
python3 middleware/results/dev-loop/a11-1048/test_a11_1048.py
```
