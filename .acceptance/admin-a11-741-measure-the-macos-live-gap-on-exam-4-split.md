# A11-741: the macOS-live gap on exam 4, split into page drift, platform and the rest

Adds `macos_gap.py` (chain, repeat, spread, digest, tree-diff) with its test, a `record` input of the production-exam workflow that keeps tree digests of a macOS reading, and the committed counts under `middleware/results/production-exam-4/macos-gap/`. Foresay is not changed. A11-744 adds a test that runs `record_digest.sh` under `/bin/sh` and `bash` with apostrophes in every name, and the measured macOS figures of run 50549216925.

Acceptance:
```bash
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_macos_gap.py' -v
grep -q 'The macOS figures, measured at the same moment' middleware/results/production-exam-4/macos-gap/README.md
grep -q 'same_moment' middleware/results/production-exam-4/macos-gap/units.json
python3 - <<'PY'
import json
units = json.load(open('middleware/results/production-exam-4/macos-gap/units.json'))
for name, builds in units['chain'].items():
    for build, v in builds.items():
        assert sum(v['byCause'].values()) == v['misses'] == v['units'] - v['agreed'], (name, build)
spread = json.load(open('middleware/results/production-exam-4/macos-gap/spread.json'))
assert spread['159.0.8154.6']['movedPoints'] == 4.3 and spread['159.0.8154.6']['pagesInBoth']['pages'] == 18
assert abs(spread['159.0.8154.6']['pagesInBoth']['first']['percent'] - spread['159.0.8154.6']['pagesInBoth']['second']['percent']) < 0.2
PY
python3 -c "import yaml; yaml.safe_load(open('.github/workflows/production-exam.yml'))"
```
