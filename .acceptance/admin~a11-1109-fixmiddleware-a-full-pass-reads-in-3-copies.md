# A11-1109: one memory rule for any number of copies

A full pass read in 3 copies on an idle host: more than 8 copies were counted at their measured share, 8 or fewer at their 2304 MiB limit each. Now `n` copies need what they use together (1037 MiB each, from `results/dev-loop/a11-1069/copies.md`) and room for one to grow to its limit. Workers that share one limit (`SHARDS=1`, the round readers) are counted as before. The opening line names each thing that lowered the copies.

no-release: the development loop's scripts, tests and notes only; nothing of the published package changes.

Acceptance:
```bash
sh -n middleware/agreement/budget.sh
sh -n middleware/agreement/dev_loop.sh
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_budget.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_reading_turn.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_dev_loop.py'
```
