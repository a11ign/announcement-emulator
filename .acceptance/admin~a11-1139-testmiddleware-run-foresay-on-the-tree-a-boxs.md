# Foresay run on the tree a box's NVDA had

`middleware/agreement/box_tree/` swaps the box's buffer under Foresay's NVDA side and sorts each missed unit. The first command needs no NVDA and reads the committed sorting. The second needs the NVDA layout `EMU_DOWNLOADS` names.

Acceptance:
```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_a11_1139_box_tree.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1139_box_tree.py' -v
```
