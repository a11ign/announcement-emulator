# A11-739: the fourth production exam

Adds `middleware/results/production-exam-4/` (rule, 400 candidates, the 27 frozen pages, the fleet records, Linux frozen and macOS live readings of Foresay at #148's merge commit, README and figures) and the driver changes the exam needed: categories taken in turn, a JavaScript-dialog drop in the census and the gate, exam 3 and later sharing the viewport path, round 4.8, and a `foresay` commit input for `production-exam.yml`.

Acceptance:
```bash
cd middleware/agreement && python3 -m unittest test_production_exam test_frozen_pages test_round
cd ../results/production-exam-4
grep " fleet-records.tar.gz$" fleet-records.sha256 | sha256sum -c
python3 - <<'PY'
import json, re
f = json.load(open('figures.json'))
bars = open('bars.txt').read()
for build in ('160.0.8195.19', '159.0.8154.6'):
    for side, header in (('linuxFrozen', '===== frozen pages'), ('macosLive', '===== macos pages')):
        part = bars.split(header)[1].split('=====')[0]
        block = part.split(build)[1]
        got = re.search(r'figure: (\d+) of (\d+) units = ([\d.]+)%', block)
        e = f[build][side]
        assert (e['agreed'], e['units'], e['rate']) == (int(got[1]), int(got[2]), float(got[3])), (build, side)
assert f['verdict'] == open('README.md').read().split('\n')[0]
print('figures.json agrees with bars.txt')
PY
```
