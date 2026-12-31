# A document the focus fell back to says the title it has now (A11-1157)

Where the next key says the document has the focus, that key brings the page's title, and the document is told by it (`predictor/matching.py` `with_live_title`). A document that its title does not name keeps its name, and so does one whose page has no title now. The title is the one the page has at the key pressed after NVDA+Tab, which on the boxes comes shortly after it. A title that changes between the two keys is therefore told one key too early.

Acceptance:

```bash
cd middleware/runtime && python3 -B -m unittest test_a11_982_stops
```
