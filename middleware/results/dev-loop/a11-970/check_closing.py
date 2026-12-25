"""A11-970: the figures of closing.md against the ticket's lines: bytes at most a fifth, equal units, time per page within 5%."""
import os, re
text = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'closing.md')).read()
def rows(heading): return [[c.strip() for c in line.strip('|').split('|')] for line in text.split(f'## {heading}\n')[1].split('\n## ')[0].splitlines() if re.match(r'\| (base|branch|\d)', line)]
written = {row[0]: int(row[3]) for row in rows('Bytes written')}
assert written['branch'] * 5 <= written['base'], written
units = rows('Units'); assert len(units) == 3 and all(r[1] == r[2] and r[3] == r[4] for r in units), units
times = rows('Time per page'); assert len(times) == 2 and all(abs(int(r[2]) / int(r[1]) - 1) <= 0.05 for r in times), times
print('the figures of closing.md meet the lines')
