# A11-1079: a tree is from before the key only if its read had ended by the key

Foresay no longer lists a page a second time as the test's first key left it. A tree still being read when the key was pressed, or read after it, is not taken for the page at rest. The cause and the replay comparison: `middleware/results/dev-loop/a11-1079/closing.md`.

The tests use stand-ins and need no NVDA.

Acceptance:
```bash
set -eu
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1079_read_over_the_key.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_935_last_load_tree.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_968_quiet_after_a_key.py' -v
```
