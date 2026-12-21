"""A11-798: every raw miss of the exam is in one pattern, and only one.

    python3 check_patterns.py <results dir>        e.g. middleware/results/production-exam-5

`patterns.json` is `{"patterns": [{"id", "name", "count", "pages", "readings": {reading: n}, "misses": [{"reading", "page", "channel", "index"}]}]}`. A reading is the path of a scored reading's `misses.json` under the results folder's
`held-out/` (`<build>/<reading>`), and every `misses.json` there is read, `page state` rows included. The check fails when a miss is in no pattern or in two, when a pattern names a miss that no reading has,
and when a pattern's count, its pages or its count in a reading is not what its misses give. It changes no figure."""
import collections, json, os, sys

KEPT = ('held-out',)


def load(path):
    with open(path, encoding='utf-8') as f: return json.load(f)


def raw_misses(results):
    """{(reading, page, channel, index)} of every `misses.json` under `<results>/held-out`, the macOS and live readings' folders beside it included."""
    found = set()
    for root, _, files in os.walk(results):
        if 'misses.json' not in files: continue
        parts = os.path.relpath(root, results).split(os.sep)
        if parts[0] not in KEPT and not (len(parts) > 1 and parts[1] in KEPT): continue
        reading = '/'.join(parts[parts.index('held-out') + 1:])
        if parts[0] != 'held-out': reading = parts[0] + ':' + reading
        for m in load(os.path.join(root, 'misses.json'))['misses']: found.add((reading, m['address'], m['channel'], m['i']))
    return found


def key_of(miss): return (miss['reading'], miss['page'], miss['channel'], miss['index'])


def check(raw, patterns):
    """The list of what is wrong, empty when every miss is in exactly one pattern and every count is right."""
    problems, owner = [], {}
    for pattern in patterns:
        seen = collections.Counter(key_of(m) for m in pattern['misses'])
        for key, n in seen.items():
            if n > 1: problems.append(f"{pattern['id']} names {key} {n} times")
            if key not in raw: problems.append(f"{pattern['id']} names a miss that no reading has: {key}")
            elif key in owner and owner[key] != pattern['id']: problems.append(f"{key} is in {owner[key]} and in {pattern['id']}")
            owner[key] = pattern['id']
        if pattern['count'] != len(seen): problems.append(f"{pattern['id']} says {pattern['count']} misses, its list has {len(seen)}")
        pages = len({k[1] for k in seen})
        if pattern['pages'] != pages: problems.append(f"{pattern['id']} says {pattern['pages']} pages, its misses are on {pages}")
        by_reading = collections.Counter(k[0] for k in seen)
        if pattern['readings'] != dict(by_reading): problems.append(f"{pattern['id']} says {pattern['readings']} by reading, its misses give {dict(by_reading)}")
    problems += [f"a miss is in no pattern: {key}" for key in sorted(raw - set(owner))]
    ids = [p['id'] for p in patterns]
    problems += [f"two patterns are called {i}" for i, n in collections.Counter(ids).items() if n > 1]
    return problems


def main(argv):
    if len(argv) != 1: sys.exit(__doc__)
    results = argv[0]
    raw, patterns = raw_misses(results), load(os.path.join(results, 'patterns.json'))['patterns']
    problems = check(raw, patterns)
    for p in problems[:50]: print(p)
    if problems: print(f"{len(problems)} problems", file=sys.stderr); return 1
    print(f"{len(raw)} misses in {len(patterns)} patterns, each in one")
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
