# The walk of a live page starts with the page where NVDA's read-through left it (A11-1199)

With `scrollAsNvda`, the page is given every scroll of the read-through, in order, before the first quick-navigation key (rules.md `sweep-scroll`; NVDA `browseMode.py:1973`, `cursorManager.py:444`). The words over the generated pages of `middleware/sample-suite/pages/a11-1199` need NVDA's source and Playwright with a Chromium: they skip without them.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1199_read_through_scrolls.py' && python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1127_*.py' && python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1155_held_reads.py' && node --test middleware/src/lists-as-nvda.test.ts
```
