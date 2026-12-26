# A button the scroll swaps is listed as the scrolled page shows it (A11-996)

A button of a `load` that the scroll drops, with another shown as the same child of the same element, is listed as that other one where the next button below needs a scroll (18689's "MENU"). "Unavailable" and "visited" get no rule: their causes are in `middleware/results/dev-loop/a11-996/closing.md`, with the replayed pages' before and after. The replay needs the agents host and is not part of the block.

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_996_swapped_by_the_scroll.py'
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_971_scroll_is_no_late_load.py'
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_987_taken_by_the_scroll.py' -k WalkedOnceUp -k WhatTheSweeperIsSent
```
