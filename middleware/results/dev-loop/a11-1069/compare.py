"""A11-1069: copies.md's text and score figures of the four readings: `python3 compare.py <out dir of capacity.py run>`. Counts alone."""
import collections, glob, itertools, json, os, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'agreement'))
import capacity, reading_diff, only_pages, dev_loop as loop

night = sys.argv[1]
runs = capacity.load(os.path.join(night, 'runs.json'))['runs']
names = {(8, 1): '8a', (12, 1): '12', (16, 1): '16', (8, 2): '8b'}
told, scored, every = {}, {}, {}
for run in runs:
    name = names[run['size'], run['number']]
    records = reading_diff.read_records(run['readings'], capacity.BUILD)
    told[name] = {port: reading_diff.told_lines(of) for port, of in records.items()}
    work = os.path.join(night, f"{run['size']}-{run['number']}", 'only', 'after')
    rounds = [(path[len(os.path.join(work, 'pages-')):-len('.json')], loop.load(path)) for path in sorted(glob.glob(os.path.join(work, 'pages-*.json')))]
    scored[name] = only_pages.side_pages(work, rounds, [capacity.BUILD])
    every[name] = sum(loop.load(path)[capacity.BUILD]['devtools-linux'] for path in glob.glob(os.path.join(work, 'scored', '*', 'all-units.json')))

print('== score: pages compared, units, agreed, misses, all units, figure, coverage')
for name, pages in scored.items():
    good = [p for p in pages.values() if 'not' not in p]
    units = sum(len(p['units']) for p in good); misses = sum(len(p['misses']) for p in good)
    print(name, len(pages), len(good), units, units - misses, misses, every[name], f'{100 * (units - misses) / units:.2f}', f'{100 * units / every[name]:.2f}', dict(collections.Counter(p['not'] for p in pages.values() if 'not' in p)))
common = [key for key in scored['8a'] if all('not' not in s[key] for s in scored.values())]
print('== on the units all readings have:', len(common), 'pages')
shared = {key: set.intersection(*(s[key]['units'] for s in scored.values())) for key in common}
total = sum(map(len, shared.values()))
for name, pages in scored.items():
    print(name, total, sum(len(set(pages[key]['misses']) & shared[key]) for key in common))
print('== causes of misses')
causes = {name: collections.Counter(m['cause'] for p in pages.values() if 'not' not in p for m in p['misses'].values()) for name, pages in scored.items()}
for cause in sorted(set().union(*causes.values())): print(cause, [causes[n][cause] for n in scored])

order = [n for n in ('8a', '8b', '12', '16') if n in told]
ports = sorted(set().union(*told.values()))
channels = sorted(set().union(*(set(page) for reading in told.values() for page in reading.values())), key=str)
print('== text: pages', len(ports))
for a, b in itertools.combinations(order, 2):
    pages_differing = sum(told[a].get(p, {}) != told[b].get(p, {}) for p in ports)
    per = {}
    for channel in channels:
        got = [reading_diff.lines_differing(told[a].get(p, {}).get(channel, []), told[b].get(p, {}).get(channel, [])) for p in ports]
        per[channel] = (sum(bool(x) for x in got), sum(got))
    print(a, b, 'pages', pages_differing, {k: v for k, v in per.items() if v[1]})
print('channels', {c: {n: sum(len(page.get(c, [])) for page in told[n].values()) for n in order} for c in channels})

print('== state lines told', {n: sum(len(page.get('state', [])) for page in told[n].values()) for n in order})
