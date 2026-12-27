# A replay waits while a full pass or an exam is being read

`compare_replays.py` and `replay_pass.sh` wait for a `dev_loop.sh --full` pass or a `production_exam.sh` reading to end before they ask for a lease, and a replay already running starts no other recording until then. The signal is slot 1 of the readings' lock, looked at and never taken.

No NVDA, browser or fleet is needed. The holders in the tests are stand-ins that take a lock in a temporary `HOME`.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_replays_wait.py'
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_elastic_pool.py'
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_replay_pass.py'
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_changed_pages.py'
grep -n 'A11-1036' middleware/results/dev-loop/README.md
```
