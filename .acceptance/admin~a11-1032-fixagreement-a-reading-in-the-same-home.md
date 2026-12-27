# A replay runs from a bundle of its own, and a ticket reads only in its own home

`compare_replays.py` and `replay_pass.py` take each build's bundle into `~/.local/share/a11ign/replay-bundles/<hash>/` as they start and run from that copy, so a reading that re-installs the bundle of the home no longer spoils a replay under way. From a ticket's worktree, `dev_loop.sh` refuses a home of another ticket or of the Owner and says which home to use.

No NVDA, browser or fleet is needed.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_bundle_store.py'
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_loop_home.py'
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_compare_replays.py'
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_replay_pass.py'
```
