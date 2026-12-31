# A page's time starts when its container has begun (A11-1197, step 2 of 2)

A copy that waits in the compute server's cluster queue no longer has that wait in the page's recorded time, and the monitoring is told `copy-start` once the container has begun. A copy in a scope is as before.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_a11_1197_page_time.py' \
  && python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_a11_1197_side_by_side.py' \
  && python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_page_queue.py' \
  && python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_copy_limit.py' \
  && (cd middleware/agreement && python3 -B -m unittest monitor.test_send)
```
