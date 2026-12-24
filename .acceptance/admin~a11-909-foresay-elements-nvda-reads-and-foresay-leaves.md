# A11-909, step 3 of 4: image maps, pictures in links, a wrapper's listener

An image with a map and a name is one graphic with that name; an unnamed `<svg>` that is all a link holds is a graphic of no text; a click listener added during the load to the box that holds most of the page is not heard. The replayed before and after are in `middleware/results/dev-loop/a11-909/step-3.md`.

The commands need no browser, no fleet and no NVDA source; the one test that uses NVDA's source is skipped without it and runs in CI's `runtime-nvda` job.

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_909_pictures.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_909_loading_and_frames.py' -v
```
