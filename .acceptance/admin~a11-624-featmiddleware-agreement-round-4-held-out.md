# A11-624: round four of the agreement measurement, on 34 fresh held-out pages

Round four's pages, rule, fleet records, readings, bars and miss causes are committed under `middleware/results/agreement-round-4/`. The figures are in `supported-versions.json` and `middleware/README.md`; earlier rounds stay as the record. The two freezes pass their check, the sharding scripts' tests pass, and `bars` and `causes` reprint the committed `bars.txt` and `causes.txt` from the committed records.

Acceptance:
```bash
set -eu
R=middleware/results/agreement-round-4
python3 -m unittest discover -s middleware/agreement -t middleware/agreement
W="$(mktemp -d)"
trap 'rm -rf "${W:?}"' EXIT
mkdir "$W/records"
python3 middleware/agreement/round2_records.py unpack "$R" "$W/records"
python3 middleware/agreement/round2_records.py bars "$R" | diff - "$R/bars.txt"
python3 middleware/agreement/round2_records.py causes "$R" | diff - "$R/causes.txt"
# freeze 1 (pages and rule) holds at its own commit, and no fleet capture is older than it; freeze 2 (runtime and measure) holds at this head
python3 middleware/agreement/make_freeze.py check "$R/freeze.json" --fleet "$W/records" --head 027ec1d
python3 middleware/agreement/make_freeze.py check "$R/freeze-readings.json"
git diff --quiet origin/main -- middleware/results/agreement-round-1 middleware/results/agreement-round-2 middleware/results/agreement-round-3
(cd middleware && pnpm exec rstest run src/ci-shape.test.ts)
```
