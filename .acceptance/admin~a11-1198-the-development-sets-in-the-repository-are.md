# The development sets in the repository are our own reader's captures (A11-1198)

The three development sets (`frozen-pages-1920x1080`, `production-exam-4`, `production-exam-5`, all `-nvda-2026-3-2`) are now captures of fleet job `fj-20261230T233025Z-17bbf7`, read by our own reader, whole in their archives: no record is read from the host. `dev_loop.sh --only` names the reader of the fleet records it scored against.

Acceptance:

```bash
bash -c 'set -e; export HOME="$(mktemp -d)"; for s in frozen-pages-1920x1080 production-exam-4 production-exam-5; do o="$(mktemp -d)"; python3 -B middleware/agreement/round2_records.py unpack "middleware/results/$s-nvda-2026-3-2" "$o"; cp "middleware/results/$s-nvda-2026-3-2/fleet-records.sha256" "$o/"; (cd "$o" && sha256sum -c --quiet fleet-records.sha256); done'
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p test_a11_1198_own_reader.py
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p test_a11_1018_records.py
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p test_only_pages.py
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p test_round2_records.py
python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p test_a11_930_clickable.py
```
