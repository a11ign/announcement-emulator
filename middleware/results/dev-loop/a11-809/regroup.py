"""python3 -I regroup.py <scored/production-exam-5 dir> <exam patterns.json> <out.json>: every miss of a reading of exam 5's pages in one pattern. Writes ports and kinds only."""
import collections, glob, json, os, re, sys
scored, exam, out = sys.argv[1:]
old = {(m['reading'], m['page'], m['channel'], m['index']): p['id'] for p in json.load(open(exam))['patterns'] for m in p['misses']}
STATE = r'(, )?\b(selected|not selected|expanded|collapsed|unavailable|checked|not checked|pressed|not pressed|visited|off screen)\b'
OF_ONE_WORD = (('clickable', 'P05'), ('off screen', 'P06'), ('visited', 'P04'))
KEPT_OUT_OF_P01 = ('P02', 'P04', 'P05', 'P06', 'P07', 'P10')      # a miss of a budget list leaves P01 only for the shape of one of these


def words(text): return sorted(re.findall(r'\w+', text.lower()))


def without(text, pattern): return re.sub(r'\s+', ' ', re.sub(pattern, '', text)).strip(' ,')


def shape(channel, said, predicted):
    """The pattern of a miss by what NVDA said and Foresay predicted, and nothing else."""
    if channel.startswith(('typ', 'field')) and (not predicted or said.isdigit()): return 'P12'
    if not predicted: return 'P11' if channel == 'formFields' else 'P14'
    if 'Punkt' in said and ' dot ' in f' {predicted} ': return 'P10'
    for word, pattern in OF_ONE_WORD:
        alone = rf'(, )?\b{word}\b(, )?'
        if (word in said) != (word in predicted) and without(said, alone) == without(predicted, alone): return pattern
    if without(said, STATE) == without(predicted, STATE): return 'P07'
    if words(said) == words(predicted): return 'P08'
    if channel == 'links' and set(words(said)) < set(words(predicted)): return 'P02'
    return {'formFields': 'P13', 'stops': 'P09'}.get(channel, 'P14')


def placed(miss, was):
    """The pattern of a miss that exam 5 put in `was` (None where it listed no such miss)."""
    if was and was not in ('P01', 'P03'): return was
    found = shape(miss['channel'], miss['expected'] or '', miss['predicted'] or '')
    return 'P01' if was == 'P01' and found not in KEPT_OUT_OF_P01 else found


found, moved = collections.defaultdict(list), collections.Counter()
for path in sorted(glob.glob(os.path.join(scored, 'held-out', '*', '*', 'misses.json'))):
    reading = '/'.join(path.split(os.sep)[-3:-1])
    for miss in json.load(open(path))['misses']:
        was = old.get((reading, miss['address'], miss['channel'], miss['i']))
        pattern = placed(miss, was)
        if pattern != was: moved[(was or 'unlisted', pattern)] += 1
        found[pattern].append({'reading': reading, 'page': miss['address'], 'channel': miss['channel'], 'index': miss['i'], 'aside': miss['cause'] == 'page state'})
patterns = [{'id': k, 'count': len(v), 'pages': len({x['page'] for x in v}), 'readings': dict(collections.Counter(x['reading'] for x in v)), 'misses': v} for k, v in sorted(found.items())]
json.dump({'patterns': patterns}, open(out, 'w'), indent=1); open(out, 'a').write('\n')
builds = sorted({x['reading'] for p in patterns for x in p['misses']}, reverse=True)
def n(p, b, aside): return sum(x['reading'] == b and x['aside'] == aside for x in p['misses'])
rows = sorted(patterns, key=lambda p: (-sum(n(p, b, False) for b in builds), p['id']))
print('| pattern | ' + ' | '.join(f'{b.split(".")[0]} in / aside' for b in builds) + ' | pages |\n|---|' + '---|' * len(builds) + '---|')
for p in rows: print(f"| {p['id']} | " + ' | '.join(f'{n(p, b, False)} / {n(p, b, True)}' for b in builds) + f" | {p['pages']} |")
print('| **Total** | ' + ' | '.join(f'{sum(n(p, b, False) for p in patterns)} / {sum(n(p, b, True) for p in patterns)}' for b in builds) + ' | |')
print('\nplaced here from P01, P03 or no pattern: ' + ', '.join(f'{a} -> {b}: {c}' for (a, b), c in sorted(moved.items())))
