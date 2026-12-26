# A link the page drops while it is scrolled is not in a list NVDA walks once, upwards (A11-987)

A link, heading or graphic that a `load`'s page drew, dropped while it was scrolled and drew again is left out of its list where one walk up from the page's end made that list and the next element of the same kind below needs a scroll. A tree does not say at what depth a page drops an element, so the rule takes a drop at any depth alike: one dropped only far down, above an element that needs only a short scroll, is left out too, although NVDA's walk would meet it. #328's late-sweep rule is unchanged.

The replay of the recordings is in `middleware/results/dev-loop/a11-987/taken-by-the-scroll.md`. It needs the agents host and is not part of the block. The block runs the tests with stand-ins for NVDA. The one that runs real NVDA (`TheWords`) needs downloads of the pinned NVDA 2026.3.2 and runs with `EMU_DOWNLOADS` set to them.

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_987_taken_by_the_scroll.py' -k WalkedOnceUp -k WhatTheSweeperIsSent
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_971_scroll_is_no_late_load.py'
```
