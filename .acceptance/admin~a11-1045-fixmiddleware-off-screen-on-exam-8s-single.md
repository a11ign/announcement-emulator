# A11-1045: `off screen` of what the Tab scrolled into view

Chromium scrolls a focused element into view, and NVDA is told its state as the page then is. A tree was read only before the Tab and after the next one had scrolled back, so Foresay called such a link off the screen. The page now says at the frame after the focus that the window scrolled the element in (`scrolledTo`), and the predictor takes it as on the screen. A box in a shadow tree now counts as cutting off what is slotted into it.

The block runs the rule's tests and the listener in a real browser. The browser tests skip without Playwright and a Chromium; CI's sample-suite job runs them and fails on a skip.

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1045_seen_with_the_focus.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_931_off_screen.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1030_off_screen.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1039_cut_off.py' -v
```
