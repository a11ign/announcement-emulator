# A11-1069: how many copies of Foresay one computer runs best

The same 48 saved pages read by 8, 12 and 16 copies, and by 8 again. The result is `middleware/results/dev-loop/a11-1069/copies.md`: the processor is the limit on `agents`. `capacity.py` changed where it stopped that from being measured.

The readings need the `agents` host and its saved pages and are not part of the block.

Acceptance:

```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_capacity.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_reading_turn.py'
grep -q '^| 8 | [0-9]' middleware/results/dev-loop/a11-1069/copies.md
grep -q '^| 12 | [0-9]' middleware/results/dev-loop/a11-1069/copies.md
grep -q '^| 16 | [0-9]' middleware/results/dev-loop/a11-1069/copies.md
grep -q 'The processor is the limit' middleware/results/dev-loop/a11-1069/copies.md
bash -c '! grep -nE "http|/home/|:[0-9]{4,5}\b|\b18[0-9]{3}\b" middleware/results/dev-loop/a11-1069/copies.md'
```
