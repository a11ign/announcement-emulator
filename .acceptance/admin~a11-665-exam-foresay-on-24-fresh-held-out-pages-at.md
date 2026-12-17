# A11-665: the third production exam, at the fleet's 1920x1080 window

Foresay is read on 24 fresh held-out pages (22 compared): 94.3% (Chromium 160) and 94.0% (159) on Linux, frozen copies, 8 shards; 88.2% and 87.4% on macOS, live. The class `chromium build, stops` is 2.4% and 2.2% as the measure counts it and 0.2% and 0.0% Foresay's own, the rest judged `walk start` (`unexplained-stops.md`). The driver reads each frozen page at its recorded viewport and shards a Linux reading; the version list carries the figures.

Acceptance:
```bash
pnpm -C middleware install --frozen-lockfile
pnpm -C middleware run typecheck
pnpm -C middleware exec rstest run src/ci-shape.test.ts src/supported.test.ts
python3 -m unittest discover -s middleware/agreement -t middleware/agreement
for b in 160.0.8195.19 159.0.8154.6; do
  python3 - "$b" <<'PY'
import json, re, sys
b = sys.argv[1]
r = json.load(open(f'middleware/results/production-exam-3/held-out/{b}/devtools-linux/rates.json'))
h = r['headline']
text = open(f'middleware/results/production-exam-3/held-out/{b}/devtools-linux/agreement.txt').read()
assert f"{h['agreed']} of {h['units']}" in open('middleware/results/production-exam-3/README.md').read()
listed = next(x for x in json.load(open('middleware/supported-versions.json'))['builds'] if x['chromium'] == b)['measured']['devtools-linux']
assert 'production-exam-3' in listed['figure'] and abs(listed['agreement'] - h['agreed'] / h['units']) <= 0.0006
PY
done
python3 - <<'PY'
import json
for x in json.load(open('middleware/supported-versions.json'))['builds']:
    if x['chromium'] in ('160.0.8195.19', '159.0.8154.6'): assert x['earlier'][0]['round'] == 4.6
PY
python3 middleware/agreement/round2_records.py unpack middleware/results/production-exam-3 "$(mktemp -d)"
python3 middleware/agreement/frozen_pages.py refuse-address middleware/results/production-exam-3 192.168.1.108
```
