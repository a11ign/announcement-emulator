# A11-861: the reads of a page share their equal nodes

The predictor keeps several trees of each page, and each was parsed into objects of its own. A newly read tree now holds the page's last tree's objects for whatever did not change. Figures: `middleware/results/dev-loop/a11-861/memory.md`.

The command runs anywhere. One of its tests boots NVDA's source: set `EMU_DOWNLOADS` to an installed Foresay bundle (without one that test skips, and says so).

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_861_shared_nodes.py' -v
```
