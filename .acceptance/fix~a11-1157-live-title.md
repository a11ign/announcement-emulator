# A document the focus fell back to says the title it has now (A11-1157)

Where the next key says the document has the focus, that key brings the page's title, and the document is told by it (`predictor/matching.py` `with_live_title`). A document that its title does not name keeps its name, and so does one whose page has no title now. The title is the one at the next key, which comes shortly after NVDA+Tab on the boxes.

Acceptance:

```bash
cd middleware/runtime && python3 -B -m unittest test_a11_982_stops
```
