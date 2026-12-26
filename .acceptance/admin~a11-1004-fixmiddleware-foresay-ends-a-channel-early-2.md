# The predictor leaves out what a walk from the top does not meet (A11-1004, step 2 of 2)

A heading, link or image that only a scroll shows is named in the tree's key `unmetFromTop`, where NVDA's Control+Home takes the page back to its top, and the sweeper of step 1 leaves it out of a list walked down from the top. The readings, the replays and the limits are in `middleware/results/dev-loop/a11-1004/closing.md`. The NVDA walk under a step plan needs NVDA 2026.3 (`EMU_DOWNLOADS`), and the readings and replays need the agents host's recordings: none of these is part of the block.

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1004_from_the_top.py' -k TheKey -k WhatThe -k WhatIs
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_987_taken_by_the_scroll.py' -k WalkedOnceUp -k WhatTheSweeperIsSent
```
