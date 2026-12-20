# A11-765: the exam-4 pages recaptured from frozen pages, and read against

The round folder `middleware/results/production-exam-4-a11-765` (52 fleet records of 27 pages, from job fj-20261220T171106Z-1fb46e), `rounds.txt` reading it, and `pass-5.md`.

no-release: results and measurement notes only; nothing of the published package changes.

Acceptance:
```bash
set -euo pipefail
R=middleware/results/production-exam-4-a11-765
test -f $R/README.md
D=$(mktemp -d)
python3 middleware/agreement/round2_records.py unpack $R "$D"
test "$(ls "$D" | grep -c "\.f[12]\.json$")" -eq 52
! grep -rEq '(^|[^0-9.])([0-9]{1,3}\.){3}[0-9]{1,3}([^0-9]|$)' $R --include=*.json --include=*.md
grep -q '^results/production-exam-4-a11-765 snapshots=production-exam-4-a11-765$' middleware/results/dev-loop/rounds.txt
grep -q '| A11-765 5 |' middleware/results/dev-loop/README.md
test -f middleware/results/dev-loop/a11-765/pass-5.md
test -f middleware/results/dev-loop/a11-765/step-1-raw-18413-18419.md
```
