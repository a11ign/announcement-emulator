# A11-876, step 2 of 3: the replay takes a few pages, and a whole replay says why

`replay_pass.sh <out> --only <ports | worst:n | cause:name>` replays the whole recordings that hold those pages and no others, and reports the pages before and after under "These pages only, not the figure". `replay_pass.sh <out> --full "<why>"` replays the whole set and writes the reason into `pass.json`. With neither, over a full recording, it prints both forms and exits 2.

The tests need no browser, no NVDA source and no fleet.

Acceptance:

```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_replay_pass.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_only_pages.py'
```
