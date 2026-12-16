# A11-642: the second production exam, Foresay agreement on 29 new fresh pages

The exam's rule, pages, fleet records, figures and unit-by-unit verdicts are committed under `middleware/results/production-exam-2/`. The verdict is FAIL. The freeze passes its check at the commit the readings were made at, the runtime and source they read are the exam commit's, and the exam's tools pass their tests.

Acceptance:
```bash
set -eu
R=middleware/results/production-exam-2
# the tests of the tools this pull request changes; CI's `python` job runs the whole suite, whose page-selection tests need a Chromium that can launch
for tests in test_production_exam.py test_round.py; do
    python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p "$tests"
done
W="$(mktemp -d)"
trap 'rm -rf "${W:?}"' EXIT
mkdir "$W/records"
python3 middleware/agreement/round2_records.py unpack "$R" "$W/records"
# the pages and the rule were frozen before the first fleet capture, and nothing the figure is made by moved until the readings began
python3 middleware/agreement/make_freeze.py check "$R/freeze.json" --fleet "$W/records" --head 35be9a4
# the readings used the runtime and source of the exam commit
git diff --quiet 10e9c3b5d1690c71e7869edb8163351eb368af93 35be9a4 -- middleware/runtime middleware/src
# the verdict's figures are the committed readings'
python3 - <<'PY'
import json
for build, agreed in (('160.0.8195.19', 3145), ('159.0.8154.6', 3147)):
    h = json.load(open(f'middleware/results/production-exam-2/held-out/{build}/devtools-linux/rates.json'))['headline']
    assert (h['agreed'], h['units']) == (agreed, 3548), (build, h)
# the version list ships those figures, for Linux and macOS, and keeps the first exam as the latest earlier round
for build in json.load(open('middleware/supported-versions.json'))['builds']:
    if build['chromium'] not in ('160.0.8195.19', '159.0.8154.6'): continue
    for key, figure in build['measured'].items():
        folder = f"middleware/results/production-exam-2/held-out/{build['chromium']}/{key}/"
        assert figure['figure'] == folder, (build['chromium'], key, figure['figure'])
        h = json.load(open(folder + 'rates.json'))['headline']
        assert figure['units'] == h['units'] and abs(figure['agreement'] - h['agreed'] / h['units']) <= 0.0006, (key, figure['agreement'], h)
    assert build['earlier'][0]['round'] == 4.5, build['earlier'][0]['round']
PY
# no committed file names the address the copies were served at
test -z "$(grep -rlE '192\.168\.[0-9]+\.[0-9]+' "$R" "$W/records" || true)"
```
