# A11-641: the production exam, Foresay agreement on fresh held-out pages

The exam's rule, pages, fleet records, figures, miss classes and write-up are committed under `middleware/results/production-exam/`. The verdict is FAIL: both Linux readings are over 90%, and one class is over 2%. The freeze passes its check at its commit, the figures `supported-versions.json` ships are the ones in the exam's `rates.json`, and the runtime the readings used is the exam commit's.

Acceptance:
```bash
set -eu
R=middleware/results/production-exam
python3 -m unittest discover -s middleware/agreement -t middleware/agreement
W="$(mktemp -d)"
trap 'rm -rf "${W:?}"' EXIT
mkdir "$W/records"
python3 middleware/agreement/round2_records.py unpack "$R" "$W/records"
# the pages and the rule were frozen before the first fleet capture
python3 middleware/agreement/make_freeze.py check "$R/freeze.json" --fleet "$W/records" --head be30e20
# the readings used the runtime of the exam commit: nothing under runtime, and in src only the CI shape's test, moved up to the last commit the readings were made at
git diff --quiet 0dfdcdc5b7157b441a3704602c5e6c3e9c199a18 993e2b0 -- middleware/runtime middleware/src ':!middleware/src/ci-shape.test.ts'
# the shipped figures are the exam's
python3 - <<'PY'
import json
listed = {b['chromium']: b['measured'] for b in json.load(open('middleware/supported-versions.json'))['builds']}
for build, key in (('160.0.8195.19', 'devtools-linux'), ('159.0.8154.6', 'devtools-linux'), ('159.0.8154.6', 'devtools-macos')):
    entry = listed[build][key]
    rates = json.load(open(f'{entry["figure"]}rates.json'))['headline']
    assert 'production-exam' in entry['figure'] and entry['units'] == rates['units'] and abs(entry['agreement'] - rates['agreed'] / rates['units']) < 0.001, (build, key)
PY
# no committed file names the address the copies were served at
test -z "$(grep -rlE '192\.168\.[0-9]+\.[0-9]+' "$R" "$W/records" || true)"
(cd middleware && pnpm exec rstest run src/ci-shape.test.ts)
```
