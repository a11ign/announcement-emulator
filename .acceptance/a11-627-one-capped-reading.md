# A11-627: the development loop reads one capped reading at a time

The ticket's Decision MEMORY LIMIT: the loop's readings took the agents host out of memory on 2026-12-16. `dev_loop.sh` restarts itself in a systemd scope of 14 GB with no swap, keeps Chromium inside it, kills only the process that outgrows it, refuses a second
reading while one runs, and reads with 6 workers at most. The tests fake `systemd-run` and read nothing, so they need no snapshot, browser or systemd.

no-release: the agreement harness only; nothing of the published package changes.

Acceptance:
```bash
sh -n middleware/agreement/dev_loop.sh
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_dev_loop.py'
```
