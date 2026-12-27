# A11-1030: `off screen` where NVDA moves the Tab to a link outside the window

NVDA moves some Tabs itself, to the link after the one the browser focuses, which has no `focusin` of its own. At the browser's `focusin` the page now tells of the next element the Tab key reaches where it stands wholly outside the window, no scroll can bring it in and no style for the focus can move it. Where that element is NVDA's target, it is told `off screen` unless a tree of the move shows it on screen. Without the note nothing changes.

The block runs the rule's tests and the listener in a real browser. The browser tests skip without Playwright and a Chromium; CI's sample-suite job runs them and fails on a skip.

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1030_off_screen.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1027_outside_window.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_994_off_screen.py' -v
```
