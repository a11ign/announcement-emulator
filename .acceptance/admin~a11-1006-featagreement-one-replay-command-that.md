# One replay comparison command that remembers its answers

`middleware/agreement/compare_replays.py` compares two trees over recordings and keeps each answer by everything that can change it, so a base is replayed once for every ticket. It names the units that differ, asks the board for an elastic lease only when something is left to replay, and `CLAUDE.md` sends workers to it.

The real comparison (A11-1001's set, times before and after) runs on the `agents` host, where the recordings are: `middleware/results/dev-loop/a11-1006/closing.md`. The test below needs no NVDA, browser or recording.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_compare_replays.py' -v
```
