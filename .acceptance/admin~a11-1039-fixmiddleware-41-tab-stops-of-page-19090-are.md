# A11-1039: `off screen` of an element a box cuts off

Two causes on page 19090, neither the page's timing. Chromium calls a box with one side off screen where it stands at or past an edge of a box that clips it: it gives the missing side 1 pixel, and the box then meets no part of the clipping box. Foresay knew this only for a box with neither side. And a carousel's clone slide that its viewport cuts off whole is inside the window, so the trees cannot tell it from one the viewport let through: the page now says so at the frame after the focus (`cutOff`), believed with a tree that has the node off the screen or clipped.

The block runs both rules' tests and the listener in a real browser. The browser tests skip without Playwright and a Chromium; CI's sample-suite job runs them and fails on a skip.

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1039_cut_off.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_931_off_screen.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1030_off_screen.py' -v
```
