# A11-947, step 2: a reading's lease holds the memory of its shards

`dev_loop.sh` asks for its own lease with one job and `COPY_MIB` (`budget.sh`, 1280 MB) of memory to each shard. There are as many shards as pages read (for `--only`, asked and guard pages), at most 8, fewer where `WORKERS` or `SHARDS` take fewer.

Acceptance:
```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_reading_turn.py' -v
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_dev_loop.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_only_pages.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_budget.py'
grep -n "COPY_MIB" middleware/agreement/budget.sh middleware/results/dev-loop/README.md
```
