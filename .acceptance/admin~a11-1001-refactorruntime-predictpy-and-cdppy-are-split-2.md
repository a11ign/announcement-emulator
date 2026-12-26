# `axtree.py` is split by subject (A11-1001, step 2 of 2)

`middleware/runtime/axtree.py` is now `axtree.py` (the conversion), `page_raw.py`, `page_dom.py`, `node_words.py`, `node_facts.py` and `tree_sets.py`. No code changed, only where it is.

The first command compares every function, method and constant with the base by `ast.dump`, and the two scripts the page runs by their bytes. The tests convert recorded pages, and patch the browser read where it is now read. The replay of the recorded pages needs the agents host's recordings and is not part of the block (`middleware/results/dev-loop/a11-1001/closing.md`).

Acceptance:

```bash
python3 middleware/results/dev-loop/a11-1001/moved_only.py 78d7c13
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_axtree.py'
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_frame_tree.py'
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_cdp.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_replay_pass.py'
```
