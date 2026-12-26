# A replay gives its cores back as it runs out of recordings, and starts the longest first (A11-989)

`replay_pass.sh` leases its cores with `atomaut budget run --elastic`, asks `atomaut budget share` how many recordings may be under way, and starts the recordings by the work their own run did. The replayed files do not change with the order or the width.

The tests use a stand-in for the board and a clock moved by hand. The replay of the 11 pages is in `middleware/results/dev-loop/a11-989/closing.md`; it needs the agents host and is not part of the block.

no-release: the agreement harness only; nothing of the published package changes.

Acceptance:

```bash
sh -n middleware/agreement/replay_pass.sh
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_elastic_pool.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_replay_pass.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_pass_scope.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_pass_time.py'
```
