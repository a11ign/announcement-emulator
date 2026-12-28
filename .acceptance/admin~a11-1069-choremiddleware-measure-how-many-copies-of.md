# A11-1069: how many copies of Foresay one computer runs best

The same 48 saved pages read by 8, 12 and 16 copies, and by 8 again. The result is `middleware/results/dev-loop/a11-1069/copies.md`: the processor is the limit on `agents`. `capacity.py` changed where it stopped that from being measured.

The readings need the `agents` host and its saved pages and are not part of the block.

Acceptance:

```bash
(cd middleware/agreement && python3 -m unittest -b test_capacity test_reading_turn)
R=middleware/results/dev-loop/a11-1069/copies.md
for size in 8 12 16; do grep -q "^| $size | [0-9]" "$R"; done
grep -q 'The processor is the limit' "$R"
! grep -nE 'http|/home/|:[0-9]{4,5}\b|\b18[0-9]{3}\b' "$R"
```
