# An image map's areas are in no buffer, and a link that ends a page is listed

Read on 2026-12-29: 11 generated image-map pages on two boxes (fleet job fj-20261229T003533Z-3e4e0a), and Foresay's read-through, links and graphics equal theirs on Chromium 159 and 160.

The tests that compare with the boxes need NVDA's source: the `runtime-nvda` job runs them, and here they skip without it.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1101_areas.py' && python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_909_pictures.py' && python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1007_focus.py' && python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_sweep_from_the_end.py'
```
