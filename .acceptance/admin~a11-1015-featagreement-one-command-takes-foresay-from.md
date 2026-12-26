# One command takes Foresay from a merged batch to the next tickets

`middleware/agreement/next_batch.py` lists the pull requests merged since the last full pass, starts one full pass where nothing else stands in the way, compares it with the pass before and writes at most four ticket texts. It files nothing. `dev_loop.sh` gets `--since <commit>`, so that a batch is not read twice.

The tests use made-up texts, a temporary repository and HOME, and a stand-in for `dev_loop.sh`: nothing is read.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_next_batch.py'
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_dev_loop.py' -k since
```
