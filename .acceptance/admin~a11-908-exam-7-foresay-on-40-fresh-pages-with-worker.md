# A11-908: production exam 7, the macOS section

The live pages of exam 7, read on macOS at `3542d93` by CI run 51330469466 and scored as exam 6's were: 90.2% in both builds, at 91.3% (160) and 74.6% (159) coverage of the fleet's 7980 units. Build 159 lacks its shard 1, which GitHub gave no runner. The write-up is the last section of `middleware/results/production-exam-7/README.md`. No Linux page was captured or replayed. This block replaces the one #270 merged with, which checked the captures and the Linux reading.

The command needs only Python 3 and this branch. It checks, for each build: the figure, the pages compared and the interval from the committed counts; and that the write-up, `bars.txt` and `coverage-macos.json` agree, with coverage taken over all the units `coverage.json` counts.

Acceptance:

```bash
set -eu
R=middleware/results/production-exam-7
interval() { python3 middleware/agreement/exam_interval.py $R/held-out/$1/devtools-macos/page-counts.json --seed 20261223 | tail -1; }
interval 160.0.8195.19 | grep -x '90.2% of 7282 units on 36 pages, 95% interval 86.9% to 93.2%'
interval 159.0.8154.6 | grep -x '90.2% of 5956 units on 29 pages, 95% interval 86.1% to 93.7%'
grep -F '| 86.9% to 93.2% | 86.1% to 93.7% |' $R/README.md
python3 - $R <<'PY'
import json, sys
r = sys.argv[1]
load = lambda name: json.load(open(f'{r}/{name}'))
everything = {c['all'] for c in load('coverage.json')['readings'].values()}
assert len(everything) == 1, everything
total = everything.pop()
readme = open(f'{r}/README.md').read().split('## macOS (live pages, CI)')[1]
bars = open(f'{r}/bars.txt').read()
row = []
for build in ('160.0.8195.19', '159.0.8154.6'):
    found = load('coverage-macos.json')['readings'][f'devtools-macos-{build}']
    units, agreed = found['inFigure'], found['agreed']
    row.append(f'**{100 * units / total:.1f}%** ({units})')
    assert f'figure: {agreed} of {units} units = {100 * agreed / units:.1f}%' in bars, build
    assert f'({agreed} of {units})' in readme, build
assert ' | '.join(row) in readme, row
print('the write-up, the bars and the coverage agree')
PY
```
