# A link of a frame in the page's process is visited for the frame's origin, and the at-the-focus test reads its own table (A11-1184, step 1 of 2)

The browser names who asked for a navigation only for a frame in a process of its own. For one kept in the page's process, the loaded document is asked for its referrer (`middleware/runtime/visited_links.py`, `cdp.py`). The NVDA table that `test_a11_1157_at_the_focus.py` compares with was overwritten in `cc5e1a30`; it is back as `fixtures/a11-1184/opened-nvda.json`. The live tests need Chromium, Playwright and NVDA's source, and skip without them: read the count of skips.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1164_visited_links.py' && python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1164_live.py' && python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1157_at_the_focus.py'
```
