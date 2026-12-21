# A11-798 step 1 of 3: exam 5's capture and the pages that are in the exam

Commits the capture's record (`boxes.md`, `fleet-job.json`) and `held-out-pages.json`, `frozen-pages.json` and `substitutions.json` from `production_exam.py exam-pages`: 38 pages (the reserves ran out), before any reading.

Acceptance:
```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_production_exam*.py'
python3 - <<'PY'
import json
R='middleware/results/production-exam-5/'
frozen={p['address'] for p in json.load(open(R+'selection-frozen.json'))['sample']}
kept=[p['address'] for p in json.load(open(R+'held-out-pages.json'))['sample']]
assert len(kept)==38 and set(kept)<=frozen and kept==[p['address'] for p in json.load(open(R+'frozen-pages.json'))['sample']]
sub=json.load(open(R+'substitutions.json'))
assert len(sub)==10 and sum(1 for s in sub if s['in'])==8 and all(s['out'] not in kept for s in sub)
reserves=[p['address'] for p in json.load(open(R+'selection-frozen.json'))['sample'] if p['role']=='reserve']
assert [s['in'] for s in sub if s['in']]==reserves
PY
! grep -rn '192\.168\.' middleware/results/production-exam-5
```
