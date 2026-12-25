# A11-947, step 3: two readings at once, 6 shards together

At most `READINGS_AT_ONCE` (2) readings run, with no more than `SHARDS_AT_ONCE` (6) shards, each in a `DEV_LOOP_HOME` of its own. A full pass and the exam's readings run alone. The proof that two read the same as one is `middleware/results/dev-loop/a11-947/proof.md`.

Acceptance:
```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_reading_turn.py' -v
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_page_ports.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_dev_loop.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_follow_service.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_production_exam.py'
grep -n "READINGS_AT_ONCE = 2\|SHARDS_AT_ONCE = 6" middleware/agreement/reading_turn.py
grep -n "All 3 pairs are equal" middleware/results/dev-loop/a11-947/proof.md
```
