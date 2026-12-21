"""A11-798: every raw miss of the exam is in one pattern, and only one.

    python3 check_patterns.py <results dir>        e.g. middleware/results/production-exam-5

`patterns.json` is `{"patterns": [{"id", "name", "count", "pages", "readings": {reading: n}, "misses": [{"reading", "page", "channel", "index"}]}]}`, and each pattern also has either `tickets` (the keys of the tickets that cover it)
or `request` (the text to hand the ticket writer, for a pattern no ticket covers yet). A reading is the path of a scored reading's `misses.json` under the results folder's
`held-out/` (`<build>/<reading>`), and every `misses.json` there is read, `page state` rows included. The check fails when a miss is in no pattern or in two, when a pattern names a miss that no reading has,
when a pattern's count, its pages or its count in a reading is not what its misses give, and when a pattern does not have exactly one of a ticket key list or a request
of at most 7800 characters (the ticket writer's limit). It changes no figure."""
import collections, json, os, re, sys

HELD_OUT = 'held-out'
REQUEST_CHARS = 7800
TICKET_KEY = re.compile(r'[A-Z][A-Z0-9]*-[0-9]+')


def load(path):
    with open(path, encoding='utf-8') as f: return json.load(f)


def reading_of(folder_parts):
    """The reading a `misses.json` folder holds, `<build>/<reading>`, or None for a folder that holds no scored reading. A reading kept under another side's folder (`live/held-out/...`) is named `<side>:<build>/<reading>`."""
    if HELD_OUT not in folder_parts: return None
    at = folder_parts.index(HELD_OUT)
    name = '/'.join(folder_parts[at + 1:])
    return f"{folder_parts[0]}:{name}" if at else name


def raw_misses(results):
    """{(reading, page, channel, index)} of every `misses.json` under `<results>`' `held-out` folders."""
    found = set()
    for root, _, files in os.walk(results):
        reading = reading_of(os.path.relpath(root, results).split(os.sep))
        if reading is None or 'misses.json' not in files: continue
        for m in load(os.path.join(root, 'misses.json'))['misses']: found.add((reading, m['address'], m['channel'], m['i']))
    return found


def key_of(miss): return (miss['reading'], miss['page'], miss['channel'], miss['index'])


def membership_problems(raw, patterns):
    """What is wrong with which pattern holds which miss: a miss named twice, a miss no reading has, a miss in two patterns, a miss in none."""
    problems, owner = [], {}
    for pattern in patterns:
        for key, n in collections.Counter(key_of(m) for m in pattern['misses']).items():
            if n > 1: problems.append(f"{pattern['id']} names {key} {n} times")
            if key not in raw: problems.append(f"{pattern['id']} names a miss that no reading has: {key}")
            elif key in owner and owner[key] != pattern['id']: problems.append(f"{key} is in {owner[key]} and in {pattern['id']}")
            owner[key] = pattern['id']
    return problems + [f"a miss is in no pattern: {key}" for key in sorted(raw - set(owner))]


def count_problems(pattern):
    """What a pattern says of itself that its own list of misses does not give."""
    keys = {key_of(m) for m in pattern['misses']}
    said_and_found = (('misses', pattern['count'], len(keys)), ('pages', pattern['pages'], len({k[1] for k in keys})),
                      ('by reading', pattern['readings'], dict(collections.Counter(k[0] for k in keys))))
    return [f"{pattern['id']} says {said} {what}, its misses give {found}" for what, said, found in said_and_found if said != found]


def filing_problems(pattern):
    """What is wrong with how a pattern is followed up: it names the tickets that cover it, or holds the request for one, and not both."""
    tickets, request = pattern.get('tickets'), pattern.get('request')
    if (tickets is None) == (request is None): return [f"{pattern['id']} needs `tickets` or `request`, one of the two"]
    if request is None:
        named = isinstance(tickets, list) and tickets and all(isinstance(k, str) and TICKET_KEY.fullmatch(k) for k in tickets)
        return [] if named else [f"{pattern['id']} has `tickets` that are no list of ticket keys"]
    fits = isinstance(request, str) and 0 < len(request.strip()) <= REQUEST_CHARS
    return [] if fits else [f"{pattern['id']} has a `request` that is not 1 to {REQUEST_CHARS} characters"]


def check(raw, patterns):
    """The list of what is wrong, empty when every miss is in exactly one pattern and every count is right."""
    problems = membership_problems(raw, patterns)
    for pattern in patterns: problems += count_problems(pattern) + filing_problems(pattern)
    ids = collections.Counter(p['id'] for p in patterns)
    return problems + [f"two patterns are called {i}" for i, n in ids.items() if n > 1]


def main(argv):
    if len(argv) != 1: sys.exit(__doc__)
    results = argv[0]
    path = os.path.join(results, 'patterns.json')
    if not os.path.exists(path): sys.exit(f'check_patterns.py: no {path}')
    raw, patterns = raw_misses(results), load(path)['patterns']
    if not raw: sys.exit(f'check_patterns.py: no misses.json under a held-out folder of {results}')
    problems = check(raw, patterns)
    for p in problems[:50]: print(p)
    if problems: print(f"{len(problems)} problems", file=sys.stderr); return 1
    print(f"{len(raw)} misses in {len(patterns)} patterns, each in one")
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
