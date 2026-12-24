# Foresay's `off screen` on the Tab stops of 18116, 18633 and 18659 (A11-931)

Two causes. Chromium gives a side to a focusable box of no size that stands at or past an edge of a box that clips it, so it is not off screen (18116's carousel links, 18659's radios). A page that moves its track in its own focus handler can carry the focused link out of the box that clips it before NVDA reads it (18633), which only the page can tell at that moment.

The command runs the tests of both. The listener tests run in a real browser and skip where node, playwright or a Chromium is missing. The counts per page need the frozen pages on the agents host, so they are in `middleware/results/dev-loop/a11-931/closing.md` and are not run here.

Acceptance:

```bash
EMU_DOWNLOADS=/nonexistent python3 -m unittest middleware/runtime/test_a11_931_off_screen.py
```
