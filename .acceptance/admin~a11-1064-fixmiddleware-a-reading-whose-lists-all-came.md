A reading whose lists contradict its own page is not scored: a load read from a dialog that no earlier tree vouches for, an empty list from a walk that did not finish on a page that holds that kind, next to nothing on a page with content, or a load that was never swept. `dev_loop.sh` and `production_exam.sh read` read such a page once more from a clean start, and a page that fails again is named as not read and counts against coverage, not as misses. Step 2 of 2 of A11-1064.

Acceptance:
```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_own_page*.py' -v
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p test_dev_loop.py
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p test_lost_pages.py
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p test_production_exam.py
```
