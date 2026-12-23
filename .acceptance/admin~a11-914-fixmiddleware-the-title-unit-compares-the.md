# A11-914: the browser window's words come off the fleet's title before it is compared

The fleet's title was `Home - Profile 1 - Microsoft Edge` where Foresay said `Home`. `measure.py` now takes the window's words off the fleet's title, and `production_exam.py` uses the same rule. Exam 7, scored again from its kept readings, is in `middleware/results/production-exam-7/scored-after-a11-914/`: 97.1% (160) and 97.2% (159), beside the published 96.6% and 96.7%.

The command needs Python 3 with PyYAML and a full clone of this branch; no fleet, no browser, no NVDA source and none of the host's saved pages (the one test that needs NVDA's source skips without it). It checks: the title cases; that exam 7's published score files are untouched; and that the new score differs from the published one only by the 40 title units of each build.

Acceptance:

```bash
set -eu
T=middleware/agreement
for p in test_window_title.py 'test_production_exam*.py'; do python3 -m unittest discover -s $T -t $T -p "$p"; done
R=middleware/results/production-exam-7
git diff --exit-code 35d60f96dcfc -- $R/held-out $R/bars.txt $R/causes.txt $R/pages.md $R/passive-runs.json
python3 - <<'PY'
import json
R = 'middleware/results/production-exam-7'
for build in ('160.0.8195.19', '159.0.8154.6'):
    where = f'held-out/{build}/devtools-linux'
    before, after = (json.load(open(f'{at}/{where}/misses.json')) for at in (R, f'{R}/scored-after-a11-914'))
    assert before['status'] == after['status']
    assert [m for m in before['misses'] if m['channel'] != 'title'] == after['misses']
    assert len(before['misses']) - len(after['misses']) == 40
    before, after = (json.load(open(f'{at}/{where}/page-counts.json')) for at in (R, f'{R}/scored-after-a11-914'))
    assert before.keys() == after.keys() and len(after) == 40
    assert all(after[p] == {'units': c['units'], 'agreed': c['agreed'] + 1} for p, c in before.items())
    print(build, 'only the 40 titles changed')
PY
```
