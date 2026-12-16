# A11-630: the fleet and Foresay measured on the same saved copies of the development pages

`middleware/agreement/frozen_pages.py`, `frozen_record.mjs` and `frozen_pages.sh` save each development page once, serve the copy from the agents host, gate it against the live load, and score the fleet's records and Foresay's readings on it with the unchanged measure. `middleware/results/frozen-pages/README.md` reports 64 frozen pages (60 compared), the fleet's agreement with itself on them, the live figure for the same pages, and the classes left. Every figure is a DEVELOPMENT figure on SEEN pages.

The tests run the server, the rewriting, the gate and the scoring steps with no fleet, no network and no browser (two need `node`). The second half of the block reads the committed results: the records unpack against their hashes, two records for each page; the README says what `figures.json` says, on 20 or more pages; no private address is in any file, the records included. The fleet capture and Foresay's readings themselves cannot be re-run here: their job ID and times are in the README.

Acceptance:
```bash
set -eu
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_frozen_pages.py' -v
python3 - <<'CHECK'
import json, os, re, sys, tarfile, tempfile
sys.path.insert(0, 'middleware/agreement')
import round2_records as records
here = 'middleware/results/frozen-pages'
pages = json.load(open(f'{here}/frozen-pages.json'))['sample']
with tempfile.TemporaryDirectory() as out:
    records.unpack(here, out)
    found = sorted(n for n in os.listdir(out) if n.endswith('.json'))
assert found == sorted(n for p in pages for n in records.names_of(p['address'])), 'two records for each frozen page'
readme = open(f'{here}/README.md').read()
assert 'DEVELOPMENT figure on SEEN pages' in readme.splitlines()[0]
figures = json.load(open(f'{here}/figures.json'))
for build, same in figures['samePages'].items():
    frozen, live = figures['sides']['frozen'][build], figures['sides']['live'][build]
    assert same['pages'] >= 20 and frozen['pages'] >= 20 and frozen['fleetSelf']['units'] > 0
    for rate in (frozen['rate'], frozen['fleetSelf']['rate'], live['rate'], same['live']['rate'], same['frozen']['rate']):
        assert f'{rate}%' in readme, (build, rate)
    print(build, 'frozen', frozen['rate'], 'fleet self', frozen['fleetSelf']['rate'], 'live', live['rate'], 'same pages', same['pages'])
private = re.compile(rb'(?<![\d.])(192\.168|10\.\d{1,3}|172\.(1[6-9]|2\d|3[01]))\.\d{1,3}\.\d{1,3}(?![\d.])')
for name in os.listdir(here):
    if not name.endswith('.tar.gz'): assert not private.search(open(f'{here}/{name}', 'rb').read()), name
with tarfile.open(f'{here}/fleet-records.tar.gz') as archive:
    for entry in archive.getmembers():
        if entry.isfile(): assert not private.search(archive.extractfile(entry).read()), entry.name
print('ok')
CHECK
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_*.py'
```
