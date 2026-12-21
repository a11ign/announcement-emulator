# A11-798 step 3 of 3: how each of exam 5's miss patterns is followed up

Each pattern in `patterns.json` now has `tickets` (P01: A11-804, A11-805; P03: A11-807) or a `request` for the ticket writer, and `check_patterns.py` fails a pattern with neither. Requests for P06, P04 and P05 are in the run's `writer-request.json`; the other nine are ready and not sent. The P04, P05, P09 and P14 text is corrected against the miss rows.

Acceptance:
```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_check_patterns.py'
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_page_counts.py'
python3 middleware/agreement/check_patterns.py middleware/results/production-exam-5
python3 - <<'PY'
import json
P=json.load(open('middleware/results/production-exam-5/patterns.json'))['patterns']
assert {p['id']:p['tickets'] for p in P if 'tickets' in p}=={'P01':['A11-804','A11-805'],'P03':['A11-807']}
assert len([p for p in P if 'request' in p])==12
PY
R=middleware/results/production-exam-5
for b in 160.0.8195.19 159.0.8154.6; do python3 middleware/agreement/exam_interval.py $R/held-out/$b/devtools-linux/page-counts.json | tail -1; done
python3 - <<'PY'
import json
R='middleware/results/production-exam-5/held-out/'
for b,(a,u) in {'160.0.8195.19':(4471,4763),'159.0.8154.6':(4489,4763)}.items():
    r=json.load(open(R+b+'/devtools-linux/rates.json')); c=json.load(open(R+b+'/devtools-linux/page-counts.json'))
    assert (r['headline']['agreed'],r['headline']['units'])==(a,u)
    assert sum(v['agreed'] for v in c.values())==a and sum(v['units'] for v in c.values())==u and len(c)==35
f=json.load(open('middleware/results/production-exam-5/freeze-readings.json')); assert f['foresayCommit']=='30bff115f01161fe86dd511a2926ffdd4c2f821a'
PY
git diff --exit-code 1690c52 HEAD -- middleware/agreement/measure.py middleware/agreement/measure_round.sh middleware/agreement/round.py middleware/agreement/round2_records.py middleware/agreement/banner_state.py middleware/agreement/compare_builds.py
! grep -rn '192\.168\.' middleware/results/production-exam-5
```

Step 1's acceptance (the capture and the 38 pages) still holds:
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
```
