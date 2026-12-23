# A11-909, step 3 of 4, first part: causes from exam 7's pages

Three causes found on the pages the ticket's Decisions name: the landmarks compared with a walk the fleet did not make, a click listener added while the document loaded, and a focused element in a frame told as off screen. The replayed before and after are in `middleware/results/dev-loop/a11-909/step-3.md`.

The commands need no browser, no fleet and no NVDA source.

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_909_loading_and_frames.py' -v
(cd middleware/agreement && python3 -m unittest test_measure.PlannedSweeps -v)
```
