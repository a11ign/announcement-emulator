# A11-627: the development loop's harness, `middleware/agreement/dev_loop.sh`, and pass 0

One command for a pass of the fix-and-measure loop: it builds the Linux bundle and the package from the working tree, installs them into one project for each of round three's two Chromium builds, reads the development set (the pages of rounds 4, 2 and 3: SEEN pages) with Playwright's own workers as the shards, scores each round with the committed measure (`measure_round.sh`, `round.py`, `round2_records.py`, unchanged) and prints the development figure, the class table and the top miss causes. `dev_loop.py` holds its pure parts (pages, report split, sums, class table, keep rule, table row), each with a test in `test_dev_loop.py`. Every figure it prints is a DEVELOPMENT figure on seen pages, never the production figure.

Acceptance:
```bash
set -eu
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_dev_loop.py'
sh -n middleware/agreement/dev_loop.sh
D="$(mktemp -d)"; trap 'rm -rf "${D:?}"' EXIT
# the pages of rounds 4 (primary), 2 and 3 (secondary), tagged with their round (91 pages), and the committed rounds' figures summed with the same class function: no browser needed
python3 middleware/agreement/dev_loop.py pages "$D/pages.json" middleware/results/agreement-round-4 middleware/results/agreement-round-2 middleware/results/agreement-round-3 | grep -q '^91 development pages'
cmp "$D/pages.json" middleware/results/dev-loop/dev-pages.json
python3 middleware/agreement/dev_loop.py figure "$D/out" agreement-round-4=middleware/results/agreement-round-4 agreement-round-2=middleware/results/agreement-round-2 agreement-round-3=middleware/results/agreement-round-3 --secondary agreement-round-2 --secondary agreement-round-3 | head -1 | grep -q '^Development figure on SEEN pages'
# a whole pass runs on the agents host: middleware/agreement/dev_loop.sh <out dir>   (about 20 minutes with 8 workers; the table in middleware/results/dev-loop/README.md says what each pass took)
```
