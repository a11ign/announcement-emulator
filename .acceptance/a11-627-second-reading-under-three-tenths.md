# A11-627: a second reading only when a pass is decided by under 0.3 points

The keep rule's tool asks for a second reading when the figure moved by under 0.3 points, not under 1, and the loop's notes say build 160 alone decides a pass until replay scoring lands.

Acceptance:
```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_dev_loop.py'
grep -q "a pass reads build 160 alone to decide" middleware/results/dev-loop/README.md
```
