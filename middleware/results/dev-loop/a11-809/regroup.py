"""python3 -I regroup.py <scored/production-exam-5 dir> <exam patterns.json> <out.json>: every miss of a reading of exam 5's pages in one pattern. Writes ports and kinds only."""
import collections, glob, json, os, re, sys
scored, exam, out = sys.argv[1:]
old = {(m['reading'], m['page'], m['channel'], m['index']): p['id'] for p in json.load(open(exam))['patterns'] for m in p['misses']}
STATE = r'(, )?\b(selected|not selected|expanded|collapsed|unavailable|checked|not checked|pressed|not pressed|visited|off screen)\b'
def words(t): return sorted(re.findall(r'\w+', t.lower()))
def without(t, pattern): return re.sub(r'\s+', ' ', re.sub(pattern, '', t)).strip(' ,')
def shape(m, e, p):
    if m['channel'].startswith(('typ', 'field')) and (not p or e.isdigit()): return 'P12'
    if not p: return 'P11' if m['channel'] == 'formFields' else 'P14'
    if 'Punkt' in e and ' dot ' in f' {p} ': return 'P10'
    for word, pid in (('clickable', 'P05'), ('off screen', 'P06'), ('visited', 'P04')):
        if (word in e) != (word in p) and without(e, rf'(, )?\b{word}\b(, )?') == without(p, rf'(, )?\b{word}\b(, )?'): return pid
    if without(e, STATE) == without(p, STATE): return 'P07'
    if words(e) == words(p): return 'P08'
    if m['channel'] == 'links' and set(words(e)) < set(words(p)): return 'P02'
    return {'formFields': 'P13', 'stops': 'P09'}.get(m['channel'], 'P14')
found, moved = collections.defaultdict(list), collections.Counter()
for path in sorted(glob.glob(os.path.join(scored, 'held-out', '*', '*', 'misses.json'))):
    reading = '/'.join(path.split(os.sep)[-3:-1])
    for m in json.load(open(path))['misses']:
        key = (reading, m['address'], m['channel'], m['i'])
        was = old.get(key)
        keep = was and was not in ('P01', 'P03')
        pid = was if keep else shape(m, m['expected'] or '', m['predicted'] or '')
        if was == 'P01' and pid not in ('P02', 'P04', 'P05', 'P06', 'P07', 'P10'): pid = 'P01'      # what remains of the budget lists keeps its name: only a shape of another pattern moves a row
        if not keep and pid != was: moved[(was or 'unlisted', pid)] += 1
        found[pid].append({'reading': reading, 'page': m['address'], 'channel': m['channel'], 'index': m['i'], 'aside': m['cause'] == 'page state'})
patterns = [{'id': k, 'count': len(v), 'pages': len({x['page'] for x in v}), 'readings': dict(collections.Counter(x['reading'] for x in v)), 'misses': v} for k, v in sorted(found.items())]
json.dump({'patterns': patterns}, open(out, 'w'), indent=1); open(out, 'a').write('\n')
builds = sorted({x['reading'] for p in patterns for x in p['misses']}, reverse=True)
def n(p, b, aside): return sum(x['reading'] == b and x['aside'] == aside for x in p['misses'])
rows = sorted(patterns, key=lambda p: (-sum(n(p, b, False) for b in builds), p['id']))
print('| pattern | ' + ' | '.join(f'{b.split(".")[0]} in / aside' for b in builds) + ' | pages |\n|---|' + '---|' * len(builds) + '---|')
for p in rows: print(f"| {p['id']} | " + ' | '.join(f'{n(p, b, False)} / {n(p, b, True)}' for b in builds) + f" | {p['pages']} |")
print('| **Total** | ' + ' | '.join(f'{sum(n(p, b, False) for p in patterns)} / {sum(n(p, b, True) for p in patterns)}' for b in builds) + ' | |')
print('\nplaced here from P01, P03 or no pattern: ' + ', '.join(f'{a} -> {b}: {c}' for (a, b), c in sorted(moved.items())))
