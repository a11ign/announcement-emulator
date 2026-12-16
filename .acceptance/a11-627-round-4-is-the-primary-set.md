# A11-627: round 4 is the primary development set, and passes 1 to 4 are in the table

The development loop's harness judges a fix on round 4's pages; rounds 2 and 3 are summed apart and never keep or drop one (the ticket's Decisions). `keep` refuses figures of different rounds, `--score-only` of a macOS reading works beside its Linux pass, and `rounds.txt` lines with trailing blanks stay secondary. No runtime file changes: passes 1 and 4 tried fixes, and the keep rule dropped both. Every figure of the loop is a DEVELOPMENT figure on seen pages.

Acceptance:
```bash
set -eu
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_dev_loop.py'
sh -n middleware/agreement/dev_loop.sh
D="$(mktemp -d)"; trap 'rm -rf "${D:?}"' EXIT
# the committed rounds' figures summed, round 4 as the primary set and rounds 2 and 3 apart: no browser needed
python3 middleware/agreement/dev_loop.py figure "$D/out" agreement-round-4=middleware/results/agreement-round-4 agreement-round-2=middleware/results/agreement-round-2 agreement-round-3=middleware/results/agreement-round-3 --secondary agreement-round-2 --secondary agreement-round-3 > "$D/figure.txt"
grep -q '^PRIMARY set (agreement-round-4)' "$D/figure.txt"
grep -q '^SECONDARY set (agreement-round-2, agreement-round-3)' "$D/figure.txt"
# a macOS reading is not scored into an empty out dir: the script says it needs the Linux pass's
if sh middleware/agreement/dev_loop.sh "$D/empty" --primary-only --score-only "$D" devtools-macos > "$D/so.txt" 2>&1; then exit 1; fi
grep -q 'into the out dir of a Linux pass' "$D/so.txt"
```
