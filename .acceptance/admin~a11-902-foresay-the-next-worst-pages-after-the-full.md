# A11-902, step 2 of 4: `off screen` for an inline link round blocks, and for a fixed box above the window

A focusable inline element whose own box is a point is judged by the boxes of what it holds. A `position: fixed` box, or one inside it, is judged against the scrolled window on all four sides, unless an element above it holds it (a transform, a filter, containment, `will-change`). The whole read and the incremental one use one rule. A11-865's `shown_by_children` is kept, and is told when the box is fixed. The pages' counts before and after are in `middleware/results/dev-loop/a11-902/step-2.md`.

The test reads a made-up page's snapshot, taken in Chromium 160.0.8195.19 (`middleware/runtime/fixtures/a11-902/`). No browser, NVDA source or fleet is needed.

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_902_off_screen.py'
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_incremental.py'
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_axtree.py'
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_865_offscreen.py'
```
