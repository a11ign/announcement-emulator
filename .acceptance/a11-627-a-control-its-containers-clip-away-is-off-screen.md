# A11-627: a control its containers clip away is off screen

Chromium calls an object off screen where a box that holds it clips it away, such as a shut drawer of no height, though the object's own box is in the viewport. NVDA on the fleet says `off screen` of each link the Tab key reaches there.

Acceptance:
```bash
cd middleware/runtime && python3 -m unittest test_axtree test_round3_tab_stops
```
