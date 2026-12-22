# A11-822: justice.gov's 12-13 link misses are content the live page replaced

No runtime, sweep or measure change. The cause is recorded in `middleware/results/round-3-causes/a11-822-justice-gov-links.md`, and A11-689's write-up, which left it open, now points there.

The block checks what is committed: in all six of round 3's readings justice.gov's link misses are 44, 45, 60 and 63, each `page moved`, and both write-ups carry the settled cause. The later reads in the write-up come from the agents host and the live page, and are not checked here.

Acceptance:
```bash
set -euo pipefail
python3 - <<'PY'
import glob, json
files = sorted(glob.glob('middleware/results/agreement-round-3/held-out/*/devtools-*/misses.json'))
assert len(files) == 6, files
for path in files:
    with open(path, encoding='utf-8') as f: misses = json.load(f)['misses']
    links = [(m['i'], m['cause']) for m in misses if m['address'] == 'https://www.justice.gov/' and m['channel'] == 'links']
    assert links == [(i, 'page moved') for i in (44, 45, 60, 63)], (path, links)
PY
test -s middleware/results/round-3-causes/a11-822-justice-gov-links.md
test "$(grep -c 'a11-822-justice-gov-links.md' middleware/results/round-3-causes/a11-689-footer-link-order.md)" -eq 2
```
