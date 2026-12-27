# A11-1057 step 1: each copy has a memory limit from the kernel

A copy runs in a systemd scope with `MemoryMax` and no swap; a page over it is reported as not read, over its memory limit, and counts against coverage.

The first block holds how the report counts such a page, and needs nothing but Python. The second needs a systemd user manager, and the third a Chromium beside it: `PASS_SCOPE_REQUIRED=1` makes them fail, not skip, where either is missing. The growing page's test fails with `MemoryMax` taken out.

Acceptance:

```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_measure.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_lost_pages.py'
PASS_SCOPE_REQUIRED=1 python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_copy_limit.py' -v
PASS_SCOPE_REQUIRED=1 python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_a11_1057_two_copies.py' -v
```
