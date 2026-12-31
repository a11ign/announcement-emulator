# A named section rendered again says its name before its content (A11-1157)

Where a part of a named section comes or goes and all that has text in the section is reused, the section has its name before its content (`predictor/read_again.py` `keep_named_while_empty`), until it is rendered again with something new in it that has text. A change made and undone between two trees is not seen.

Acceptance:

```bash
cd middleware/runtime && python3 -B -m unittest test_a11_1157_named_while_empty
```
