# A11-904: a pass of the development loop tidies the passes before it

`middleware/agreement/tidy_passes.py` holds what a development-loop home keeps of its passes. `dev_loop.py tidy` lists what can go and `--apply` removes it; a pass calls it at its end, and says before it reads where less than 60 GB is free. The first removal in a home is made by hand.

Acceptance:
```bash
set -eu
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_tidy_passes.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_dev_loop.py'
sh -n middleware/agreement/dev_loop.sh
```
