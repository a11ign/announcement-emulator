# A11-908: production exam 7, the macOS section

The live pages of exam 7, read on macOS at `3542d93` by CI run 51330469466 and scored as exam 6's were: 90.2% in both builds, at 91.3% (160) and 74.6% (159) coverage of the fleet's 7980 units. Build 159 lacks its shard 1, which GitHub gave no runner. The write-up is the last section of `middleware/results/production-exam-7/README.md`. No Linux page was captured or replayed.

The command needs only Python 3 and this branch. It checks, for each build: the figure, the pages compared and the interval from the committed counts; and that the counts and coverage agree, over the units `coverage.json` counts.

Acceptance:

```bash
set -eu
R=middleware/results/production-exam-7
for b in 160.0.8195.19 159.0.8154.6; do python3 middleware/agreement/exam_interval.py $R/held-out/$b/devtools-macos/page-counts.json --seed 20261223 | tail -1; done
python3 - $R <<'PY'
import json, sys
r = sys.argv[1]
load = lambda name: json.load(open(f'{r}/{name}'))
everything = {c['all'] for c in load('coverage.json')['readings'].values()}
assert everything == {7980}, everything
for build, units, agreed, share in (('160.0.8195.19', 7282, 6572, '91.3'), ('159.0.8154.6', 5956, 5374, '74.6')):
    found = load('coverage-macos.json')['readings'][f'devtools-macos-{build}']
    assert (found['inFigure'], found['agreed']) == (units, agreed), found
    assert f'{100 * units / 7980:.1f}' == share
    bars = open(f'{r}/bars.txt').read()
    assert f'figure: {agreed} of {units} units = 90.2%' in bars
    print(build, 'ok')
PY
```
