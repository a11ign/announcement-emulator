# A11-945, step 2: the full pass fails on a page lost in one build

A page that is `not comparable` or has `no passive reading` in one build and was compared in the other now makes `dev_loop.py figure` say `FIGURE NOT VALID` with its port and exit 3, and each reading's line says the pages expected beside the pages compared.

Acceptance:
```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_lost_pages.py' -v
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_dev_loop.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_dev_loop_ends.py'
```
