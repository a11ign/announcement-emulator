# A11-970: a recorded Foresay pass writes its recordings compressed

With `--record`, each runtime packs its recording as it writes it, and a recording of a killed runtime replays up to its last whole page. The readings on the agents host are in [closing.md](../middleware/results/dev-loop/a11-970/closing.md); the block does not read pages again.

The block runs the new and changed tests with no NVDA's source (`EMU_DOWNLOADS` points nowhere), and checks the figures of closing.md against the ticket's lines: bytes at most a fifth, equal units, time per page within 5%.

Acceptance:
```bash
env EMU_DOWNLOADS=/nonexistent python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_packed_file.py'
env EMU_DOWNLOADS=/nonexistent python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_a11_970_cut_recording.py'
env EMU_DOWNLOADS=/nonexistent python3 -B -m unittest discover -s middleware/runtime -t middleware/runtime -p 'test_replay_clock.py'
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_replay_pass.py'
python3 -B -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_dev_loop.py'
python3 - <<'PY'
import re
text = open('middleware/results/dev-loop/a11-970/closing.md').read()
def rows(heading): return [[c.strip() for c in line.strip('|').split('|')] for line in text.split(f'## {heading}\n')[1].split('\n## ')[0].splitlines() if re.match(r'\| (base|branch|\d)', line)]
written = {row[0]: int(row[3]) for row in rows('Bytes written')}
assert written['branch'] * 5 <= written['base'], written
units = rows('Units'); assert len(units) == 3 and all(r[1] == r[2] and r[3] == r[4] for r in units), units
times = rows('Time per page'); assert len(times) == 2 and all(abs(int(r[2]) / int(r[1]) - 1) <= 0.05 for r in times), times
print('the figures of closing.md meet the lines')
PY
```
