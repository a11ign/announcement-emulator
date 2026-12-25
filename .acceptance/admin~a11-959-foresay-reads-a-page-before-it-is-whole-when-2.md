# A11-959, step 2: quiet is judged by when things came, and a move with no answer is said to have none

A predictor that is behind settles a page's state by when its trees came to the runtime. A focus move the browser never explained is lost as `unanswered`, never matched by a name. A move is told from the tree that was being read as it was made where the next one was read after the focus had left.

Acceptance:
```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_959_backlog.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_875_quiet_while_reading.py' -v
python3 middleware/results/dev-loop/a11-959/check_loads.py
cd middleware && npx rstest run src/format.test.ts
```
