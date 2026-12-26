# A silent Tab is answered by the next key, and a control that arrives in a shut box is off screen (A11-982, step 1 of 2)

A Tab that no `focusin` answered, with no tree read before the next key, is told as a stop on the document where that key says the document has the focus. A control the tree before the move lacks, not shown as it took the focus and clipped by a shut box, is said `off screen`.

Recordings replayed and pages read are in `middleware/results/dev-loop/a11-982/step-1.md`. They need the agents host and are not part of the block.

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_982_stops.py'
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_909_silent_tab.py'
```
