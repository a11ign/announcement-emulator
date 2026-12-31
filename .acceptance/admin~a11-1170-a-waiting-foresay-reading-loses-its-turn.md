# Waiting Foresay readings start in the order they arrived

Each `reading_turn.py start` takes a place in line, and asks the board for a lease only when no earlier place is in its way. A later reading can no longer take the turn of one that is still waiting for its lease.

A reading that ends with 77 keeps its old number: it is ahead of every reading that came after it and still stands in line, and it waits to be alone. Exception: a later reading that had already left the line when the 77 came may take one slot first.

The tests run real processes, with a stand-in `atomaut` that gives each lease when the test says so, and `dev_loop.sh`'s own `take_turn`. No browser is started and no real reading is made.

no-release: the reading's turn is tooling of the development loop, not part of the published package.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p test_reading_turn.py
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p test_capacity.py
```
