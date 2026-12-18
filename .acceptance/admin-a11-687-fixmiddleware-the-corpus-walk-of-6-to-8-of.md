# A11-687: round 3's corpus walk, measured

Adds the results note `middleware/results/dev-loop/a11-687-round3-corpus-timeouts.md`: three side-by-side corpus runs of round 3's 32 pages on `main` had no timeout, so no code changes.

Acceptance:
```bash
f=middleware/results/dev-loop/a11-687-round3-corpus-timeouts.md
test -f "$f"
for s in marksandspencer.com target.com nbcnews.com slashdot.org techcrunch.com worldtimebuddy.com independent.co.uk; do grep -q "^| $s " "$f" || { echo "missing row $s"; exit 1; }; done
grep -q "timed out | 0 | 0 | 0" "$f"
```
