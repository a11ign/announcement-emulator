"""A11-1139: Foresay's NVDA side run on the tree a box's NVDA had, to tell wrong information from a wrong rule.

Our add-on, with its setting `treeRecording`, sends the whole buffer NVDA had at each key (`VBuf_getTextInRange`'s markup) and what the browser answered of the focus. `record` reads a fetched capture, `markup` makes the
stand-in's buffer of a markup, `nodes` the platform nodes, `doc` the document NVDA's own Python reads them through, `run` presses the box's keys and walks its lists, `inputs` compares our tree with the box's and `sort`
says of each missed unit which of the two was wrong. Nothing of what Foresay ships is changed by any of it (plan A11-1139-0001).

Importing the package sets the path to the repository's `emu`, `q3` and `middleware` folders and imports no NVDA: `doc` and `run` do, and only after `predictor.nvda.boot_nvda`.

    python3 -m box_tree <job folder> --port <port> --out <folder> [--pass <dir of the pass>] [--recordings <dir>]
"""
import os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
AGREEMENT = os.path.dirname(HERE)
MIDDLEWARE = os.path.dirname(AGREEMENT)
ROOT = os.path.dirname(MIDDLEWARE)

# Inserted last is looked in first: q3 has a `measure` of its own, which is not this folder's.
for _folder in (os.path.join(ROOT, 'emu'), os.path.join(ROOT, 'q3'), os.path.join(MIDDLEWARE, 'runtime'), AGREEMENT):
    if _folder in sys.path: sys.path.remove(_folder)
    sys.path.insert(0, _folder)
