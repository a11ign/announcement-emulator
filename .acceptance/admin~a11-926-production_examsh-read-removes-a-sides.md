# A11-926: `production_exam.sh read` refuses a side and build that the home holds a score of

`read` removes `readings<walk>/<side>/<build>` before it reads. It now stops first, with nothing written or removed, where `score<walk>/<side>/round/passive-runs.json` names the build.

Both suites use temporary homes only. `test_pass_scope.py` needs a user service manager and is skipped without one.

Acceptance:
```bash
set -eu
python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_production_exam.py'
systemd-run --user --scope --collect python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_pass_scope.py'
```
