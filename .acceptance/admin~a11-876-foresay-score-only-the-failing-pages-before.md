# A11-876, step 3 of 3: `dev_loop.sh --only` scores its pages before and after, and a full pass says why

`dev_loop.sh <out> --only <ports | worst:n | cause:name>` reads those pages and the guard pages and scores them before and after under "These pages only, not the figure". `--record` keeps their recordings and leaves `recordings/current`. `dev_loop.sh <out> --full "<why>"` is a whole pass, with the reason in `pass.json`, and names itself the last full pass on the host. With neither form and no `--score-only`, it prints the forms and exits 2.

The tests need no browser, no NVDA source and no fleet.

Acceptance:

```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_dev_loop.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_replay_pass.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_only_pages.py'
```
