# A11-871: a page that has closed leaves nothing behind

The runtime kept a page, with its newest tree, until the browser restarted. `cdp.py` now forgets what it holds of a closed page's sessions and tells the predictor `closed`; the predictor lets the page go at an idle moment, after telling what `finish` would have told of it.

The command runs the tests of the browser's side, which need no NVDA. The predictor's side (`ThePredictor`: the release, the same records with and without closes, and memory after 100 pages against after 10) boots NVDA's source at the pinned release: CI's `runtime-nvda` job runs it and fails if it is skipped. To run it by hand, set `EMU_DOWNLOADS` to a layout with that release and leave out `-k TheBrowsersSide`.

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_871_closed_page.py' -k TheBrowsersSide -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_cdp.py'
```
