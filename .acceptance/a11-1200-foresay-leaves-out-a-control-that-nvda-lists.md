# A jump scrolls to a fixed control the way Chromium does (A11-1200)

A `position: fixed` element inside a box that holds it (`content-visibility`, containment, a transform and the other conditions of Chromium's `ComputeIsFixedContainer`) is now scrolled to. The made pages are in
`middleware/sample-suite/pages/a11-1200/`; the expected scroll is the browser's own `DOM.scrollIntoViewIfNeeded`.

The tests need Playwright and a Chromium, and the list over the footer page needs NVDA's source too: each skips without them.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1200_fixed_in_a_contained_box.py'
```
