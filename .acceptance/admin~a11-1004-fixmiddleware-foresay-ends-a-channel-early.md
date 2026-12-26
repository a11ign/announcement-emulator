# A walk from the top can leave elements out (A11-1004, step 1 of 2)

The sweeper leaves what the tree's key `unmetFromTop` names out of a list that was walked down from the top, as it already does with `unmetWalkingUp` for a list walked up. Nothing sets the key yet, so no prediction changes. The cause on 18686, the proof and the reach are in `middleware/results/dev-loop/a11-1004/step-1.md`. The NVDA walk under a step plan needs NVDA 2026.3 (`EMU_DOWNLOADS`), and the proof on the recordings needs the agents host's recordings: neither is part of the block.

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1004_from_the_top.py' -k TheKey
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_987_taken_by_the_scroll.py' -k WalkedOnceUp -k WhatTheSweeperIsSent
```
