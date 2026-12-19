# A11-669: the dev set and the exam's pages captured again on the steadier fleet, and Foresay read again

Results only: two new results folders (`frozen-pages-1920x1080-steady`, `production-exam-3-steady`), `dev-loop/rounds.txt` now reads the steady folder as its primary round, and one pointer line in A11-644's README. No package or tool changed.

No release: results and a rounds list only.

Acceptance:
```bash
cd middleware/results
for d in frozen-pages-1920x1080-steady production-exam-3-steady; do
  OUT="$(mktemp -d)"
  python3 ../agreement/round2_records.py unpack "$d" "$OUT"
  (cd "$d" && sha256sum -c --ignore-missing fleet-records.sha256 | grep -q 'fleet-records.tar.gz: OK')
  rm -rf "${OUT:?}"
done
python3 - <<'PY'
import json
for d in ('frozen-pages-1920x1080-steady', 'production-exam-3-steady'):
    f = json.load(open(f'{d}/figures.json'))
    for build in ('159.0.8154.6', '160.0.8195.19'):
        assert 'fleetDiffersUnits' in f['new'][build] and 'fleetDiffersUnits' in f['before'][build], (d, build)
PY
grep -v '^#' dev-loop/rounds.txt | head -1 | grep -qx 'results/frozen-pages-1920x1080-steady'
python3 -m unittest discover -s ../agreement -t ../agreement
```
