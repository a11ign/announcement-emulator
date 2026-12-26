# A full pass ends with its misses grouped by symptom (A11-1000)

`dev_loop.sh --full` runs `miss_groups.py build` after the pass's table of units is built. It writes `miss-groups.md` and `miss-groups.json` into the out dir: the units missed on both builds, grouped by what differs between the boxes' text and Foresay's and by which side says it, each group a ticket body. `--tickets <file>` marks the groups an open ticket covers.

The run on the kept pass owner-11 needs the agents host and is not part of the block.

Acceptance:

```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_miss_groups.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_dev_loop.py'
```
