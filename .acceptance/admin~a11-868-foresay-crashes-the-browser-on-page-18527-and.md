# A11-868: page 18527 is read, and a reading uses the jobs it leased

A board that answers 0 is waited for (then the whole lease is used, or given back with exit 75), pages are dealt into one run for each shard, `dev_loop.sh --only` reads a few pages and prints no figure, and the corpus walk opens a page that crashed Chromium again (3 opens at most). The cause of the crash is in `middleware/results/dev-loop/a11-868/page-18527.md`.

The commands need no browser.

Acceptance:

```bash
for t in test_budget.py test_dev_loop.py test_run_round2_readings.py test_large_walk.py test_structure_walk.py; do python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p "$t" || exit 1; done
(cd middleware && node --test src/corpus-open.test.ts)
```
