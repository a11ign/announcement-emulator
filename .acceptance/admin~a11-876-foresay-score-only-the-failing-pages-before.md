# A11-876, step 1 of 3: score a few pages of any kept reading, before and after

`middleware/agreement/only_pages.py` scores the pages asked for, and a small guard set, from a kept reading, against a named pass or the last full one. The report is headed "These pages only, not the figure" and writes no `dev-figure.json`, no `scored/` of a pass and no summed rate. `score_round.sh` is the scoring of one round, as `dev_loop.sh` does it.

The commands need no browser, no NVDA source and no fleet.

Acceptance:

```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_only_pages.py'
```
