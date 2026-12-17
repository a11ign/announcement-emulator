# A11-659 step 2: a namesake is not told for a focus move whose DOM node no tree holds

`match_focus` no longer takes an element of the same name when the browser named the move's DOM node and the tree has DOM nodes but not that one; the move is lost as `no-node`.

Acceptance:
```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_lost_focus_moves.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_pure.py' -v
```
