# A tree answers a silent Tab only if it was read after it (A11-1227, step 2)

Where the tree read for a Tab that no `focusin` answered is of the key's own millisecond and still has the focus on the element the Tab left, the next key's word that the document has the focus decides.

Acceptance:

```bash
cd middleware/runtime && python3 -m unittest test_a11_1227_tree_after_the_key test_a11_982_stops test_a11_909_silent_tab test_a11_999_past_the_last_stop && python3 ../results/dev-loop/a11-1048/check_rules.py
```
