# A11-1090: a reading books the cores its copies use

A copy of Foresay uses about 1.2 cores and a reading booked one for each. Copies and cores are now two figures (`COPY_CORES_PERCENT` in `middleware/agreement/budget.sh`): a reading asks for the cores of its copies and starts the copies its cores and memory carry. `SHARDS=<n>` takes up to 16 copies.

no-release: the agreement harness only; nothing of the published package changes.

The measured use against the lease, and the speech against main's, are in `middleware/results/dev-loop/a11-1090/lease.md`; they need readings on the agents host and are not rerun here.

Acceptance:
```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p test_budget.py
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p test_reading_turn.py
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p test_dev_loop.py
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p test_pass_time.py
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p test_capacity.py
```
