# A11-889: Foresay's misses that moved with when the page was read

Three places took a tree for something its read time does not allow. Each has a test in `middleware/runtime/test_read_time_against_keys.py`, on stand-ins and with no NVDA, browser or fleet. What was read and what each remaining miss is: `middleware/results/dev-loop/read-time-against-keys/closing.md`.

Acceptance:

```bash
set -eu
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_read_time_against_keys.py'
```
