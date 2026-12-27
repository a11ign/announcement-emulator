# A11-1027, step 2: the page says whether the focused element stood outside the window

At the frame after a focus move the page tells of an element that stands wholly outside the window, and the runtime puts `outsideWindow` on that `focusin`. A node so told, off the screen in the trees of the move, says `off screen` though a block beside it slid on or a tree was read in the middle of a scroll (18146, 18705). Without the note nothing changes.

The block runs the rule's tests and the listener in a real browser. The browser tests skip without Playwright and a Chromium; CI's sample-suite job runs them and fails on a skip.

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1027_outside_window.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_931_off_screen.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_791_off_screen.py' -v
```
