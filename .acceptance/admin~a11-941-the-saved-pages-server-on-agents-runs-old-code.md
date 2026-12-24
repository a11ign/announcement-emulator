# A11-941: the saved-pages server follows `main` by itself, and every capture and reading says what it was served

Step 1 of the plan. A service follower moves the shared server to `main` when what it runs has changed and nothing uses it. The server records a hash of what it serves for each page, captures and readings record it, and `measure.py` names a page whose two sides were served differently instead of counting a miss.

The last test of `test_follow_service` needs a user systemd and skips without one; `test_served_by`'s two tests that name shapes need NVDA's source and skip without it.

Acceptance:
```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_follow_service.py' -v
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_served_by.py' -v
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_frozen_pages*.py' -v
```
