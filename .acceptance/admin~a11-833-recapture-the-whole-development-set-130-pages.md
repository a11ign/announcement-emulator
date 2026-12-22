# A11-833 step 1: the development set on NVDA 2026.3.2, and what is still outside the figure

95.3% of the fleet's units are now in Foresay's development figure (it was 55.1%), and the figure is 97.1% / 96.9% on Chromium 160 / 159 (`middleware/results/recapture-nvda-2026-3-2/README.md`). These are development figures on seen pages. The commands run anywhere; the readings themselves need the host's saved pages.

Acceptance:

```bash
set -eu
out=$(mktemp -d)
for set in frozen-pages-1920x1080 production-exam-4 production-exam-5; do
  python3 middleware/agreement/round2_records.py unpack "middleware/results/$set-nvda-2026-3-2" "$out/$set"
done
python3 middleware/agreement/set_aside.py check middleware/results/recapture-nvda-2026-3-2
python3 - <<'PY'
import json
readings = json.load(open('middleware/results/recapture-nvda-2026-3-2/coverage.json'))['readings']
found = {}
for name, r in readings.items():
    total = found.setdefault(name.split('/')[0], [0, 0, 0])
    for i, key in enumerate(('agreed', 'inFigure', 'all')): total[i] += r[key]
print(found)
assert found == {'160.0.8195.19': [25302, 26059, 27349], '159.0.8154.6': [25260, 26059, 27349]}
PY
python3 middleware/results/recapture-nvda-2026-3-2/pages.py show middleware/results/recapture-nvda-2026-3-2/pages.json
```
