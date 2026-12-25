# A11-954: the load's lists leave out an open or closed state that the first key set

The `load` that is swept from the first key's own read says `expanded` and `collapsed` of the nodes read before the key as they were then. A node new in that read keeps its own state, and the tree a Tab stop is told from is left as read. A state that a later key set is not undone: not where the first key came in the read of the load, nor in a `late` load.

Acceptance:
```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_954_first_key_state.py' -v
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_acted_state.py' -v
```
