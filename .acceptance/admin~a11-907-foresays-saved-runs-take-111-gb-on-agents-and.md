# A11-907: one tidy for every saved run

`dev_loop.py tidy` now covers ticket folders, exam homes and a limit on a loop home, beside the passes it already cleared. Removal is gentle on the disk, and each new rule removes nothing at the end of a pass until it has been applied by hand.

Acceptance:

```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_tidy_*.py'
```
