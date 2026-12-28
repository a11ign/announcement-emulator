# A11-1084

Acceptance:

```bash
python3 middleware/sample-suite/pages/a11-1084/make.py
git diff --exit-code -- middleware/sample-suite/pages/a11-1084
test -f middleware/results/wide-set-1/walk-start/README.md
grep -q '97.85%' middleware/results/wide-set-1/walk-start/README.md
grep -q '97.76%' middleware/results/wide-set-1/walk-start/README.md
```
