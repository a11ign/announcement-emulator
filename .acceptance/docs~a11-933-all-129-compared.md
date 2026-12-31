# All 129 development pages are compared, and no answer is an inference (A11-933)

`middleware/results/two-readers-final/` holds the figures of all 129 development pages, 127 in `report.json` and 18129 and 18149 in `two-pages.json`, and none of the 42 steady differences rests on an inference: `check.py` there reads both back.

The captures behind the five traces and behind 18149's link press alone are kept on the captures' host and are not in the repository (ADR 0047), so the acceptance does not read them; the report gives their counts and times.

Acceptance:

```bash
python3 -B middleware/results/two-readers-final/check.py
```
