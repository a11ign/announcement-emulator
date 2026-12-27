# A replay takes the pages a change can touch, not a whole pass

`compare_replays.py` refuses a whole pass, and no `--recordings` at all, unless `--whole "<why>"` says why. `--changed` picks the pages on which the changed code can answer differently: at most 24, the most units first, in at most 4 recordings of the newest build, and it names what it left out. `CLAUDE.md`, the loop's documents and the tickets the loop writes say the rule.

No NVDA, browser or fleet is needed.

Acceptance:

```bash
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_compare_replays.py'
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_changed_pages.py'
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_miss_groups.py'
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_next_batch.py'
```
