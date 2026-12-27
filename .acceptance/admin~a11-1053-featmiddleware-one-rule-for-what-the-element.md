On Chromium 160 an image whose `alt` is white space only is in the tree again: the middleware launches the browser with `--disable-blink-features=AccessibilityWhitespaceOnlyAltIsEmpty`, so links, graphics, fields, headings, lists and landmarks are read as on the measured Edge. The 72 missed units on the element lists are split by cause in `middleware/results/dev-loop/a11-1053/causes.md`.

The NVDA lists test needs NVDA's source: it skips without `EMU_DOWNLOADS`, and CI's `runtime-nvda` job runs it.

Acceptance:
```bash
set -euo pipefail
cd middleware
node --test src/launch.test.ts src/config.test.ts
python3 -m unittest discover -s agreement -t agreement -p 'test_deaf_loads.py' -v
python3 -m unittest discover -s runtime -t runtime -p 'test_a11_1053*.py' -v
python3 results/dev-loop/a11-1048/test_a11_1048.py
```
