# A11-627: focus inside a shadow tree, and the unexplained stops split by evidence

The page listener tells the element that has the focus inside an open shadow tree, once for each move. The development figure's unexplained stops are split by rule into the page state of the fleet, ours and unknown.

Acceptance:
```bash
cd middleware/runtime && python3 -m unittest test_cdp
cd ../.. && python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p test_unexplained_split.py
```
