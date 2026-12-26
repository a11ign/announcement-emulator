# `off screen` at a focus stop (A11-994)

A focusable element whose clipping boxes leave nothing of it in the window, a frame's document below the window, an element that arrives hidden off the screen and a box right of the window are told `off screen`; a clipped element that a tree of the move shows is not. `test_a11_994_off_screen.py` has one class for each.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_994_off_screen.py'
```
