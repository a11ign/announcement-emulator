# The frozen-pages follower, stopped on purpose, is no failed unit

`service-uninstall` and a test's clean-up stop the follower with SIGTERM. Its unit now counts that as a clean end, so systemd logs no error for it.

Acceptance:
```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_follow_service.py' -v
```
