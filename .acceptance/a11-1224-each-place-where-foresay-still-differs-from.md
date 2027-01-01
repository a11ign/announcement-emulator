# Two of a page's events in one millisecond are ordered as the page made them (A11-1224)

A key or focus move heard before another in the same millisecond is no longer taken as coming after it. The causes of the places that still differ are in `middleware/results/dev-loop/a11-1224/causes.md`. The cases that need NVDA skip without the emulator's virtualenv and NVDA's source.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1224_order_in_one_ms.py'
python3 middleware/results/dev-loop/a11-1048/check_rules.py
```
