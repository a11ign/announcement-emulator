# A11-1003, step 2: the pictures a scroll draws and the page keeps

The graphics list now has the pictures a page draws as it is scrolled and keeps there (18514, `graphics` 12 to 14). The write-up is `middleware/results/dev-loop/a11-1003/closing.md`.

The recordings, the replays and the two readings are on the agents host, so they are not part of the block. The block runs the rule's tests on made-up trees.

Acceptance:

```bash
python3 -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_1003_two_states.py'
```
