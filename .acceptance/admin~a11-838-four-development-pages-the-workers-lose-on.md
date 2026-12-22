# A11-838, step 1 of 2: the served copies of four pages the fleet lost

`ONE_STATE_PAGES` in `middleware/agreement/frozen_pages.py` gains four keys, each applied only to the page that lists it: a limit on the live intervals of one callback (18115), an inline script left out (18143, with the recorded script beside it left out by a key that was already there), a request answered from the page's own table (18129), and two edits in a script that sent the window to the live site and asked before a reload (18149). The causes, what was removed and the fleet's captures are in `middleware/results/frozen-pages/README.md`.

The tests use made-up pages. Each repair's tests fail without it.

Acceptance:

```bash
(cd middleware/agreement && python3 -m unittest test_frozen_pages.IntervalsScript test_frozen_pages.Serve -v)
(cd middleware/agreement && python3 -m unittest test_frozen_pages)
```
