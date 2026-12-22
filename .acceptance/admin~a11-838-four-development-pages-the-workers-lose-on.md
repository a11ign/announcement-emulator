# A11-838, step 2 of 2: a check before a page joins a frozen set

`middleware/agreement/frozen_join.py` refuses a saved page the fleet would lose: one that opens a dialog, holds more than 1500 MB, leaves its own address or cannot finish inside the capture limit. `frozen_pages.sh gate` runs its local stage and `frozen_pages.sh join` its fleet stage. The check found that 18116 left for a live site during the Tab walk, so its copy gets one more edit in `ONE_STATE_PAGES`. The rules and the fleet's captures are in `middleware/results/frozen-pages/README.md`.

The tests use made-up pages, readings and records. `InABrowser` needs a project with `@playwright/test` and its Chromium, and is skipped where there is none.

Acceptance:

```bash
(cd middleware/agreement && python3 -m unittest test_frozen_join -v)
(cd middleware/agreement && python3 -m unittest test_frozen_pages)
```
