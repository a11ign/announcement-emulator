# A11-861: the reads of a page share their equal nodes

The predictor keeps several trees of each page, and each was parsed into objects of its own. A newly read tree now holds the page's last tree's objects for whatever did not change. Figures: `middleware/results/dev-loop/a11-861/memory.md`.

The command runs the tests of the sharing itself, which need no NVDA. That the predictor uses it (`ThePredictor`) boots NVDA's source at the pinned release: CI's `runtime-nvda` job runs it and fails if it is skipped. To run it by hand, set `EMU_DOWNLOADS` to an installed Foresay bundle with that release and leave out `-k Sharing`.

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_861_shared_nodes.py' -k Sharing -v
```
