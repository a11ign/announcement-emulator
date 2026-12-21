"""Page readings with many stops and few utterances (A11-807): the shape of a page whose events stopped reaching the runtime, which a test's own report did not say.

    python3 silent_readings.py <report.json> [<report.json> ...]

Each report is a Playwright JSON report of a reading (a pass of the dev loop, a batch or a shard of an exam). For each page reading in it, the walk's own record (`test-walk.json`, one `stops` entry for each Tab) is set against what
the runtime predicted (`predicted-nvda-speech.json`). The walk's moves are its distinct stops: a page whose focus goes round a few elements (a trap, a short menu) has a walk of 160 stops over 13 elements, and is told once for each, which is
not silence. A reading is listed when it has 10 or more moves and its focus utterances plus its lost focus moves are under half of them. Written for each: the report, the page (its port), the build the report names, the walk's stops
and its moves, the `focus` utterances, how many of them came from the page (those with `focusGeometry`: a focus move the page told, and not the tree's own focus), the focus moves in `lostEvents`, all utterances, and the test's status. A reading is counted once however many reports hold it (a batch's copy of a merged report): the speech attachment is what identifies it. Only counts, ports and builds are
printed, never the page's speech (ADR 0047)."""
import base64, hashlib, json, re, sys

MOST_MOVES = 10      # a walk of fewer distinct stops says too little to judge
TOLD_SHARE = 0.5      # told or lost: fewer than this share of the walk's moves


def attachment(result, name):
    """The JSON body of an attachment of a result, or None where it has none (a report that kept the file apart is not read)."""
    for a in result.get('attachments', []):
        if a.get('name') == name and a.get('body'):
            try: return json.loads(base64.b64decode(a['body']))
            except ValueError: return None
    return None


def results(suite):
    """Every (title, project, result) of a Playwright report's suite, nested ones too."""
    for spec in suite.get('specs', []):
        for t in spec.get('tests', []):
            for result in t.get('results', []): yield spec.get('title', ''), t.get('projectName', ''), result
    for child in suite.get('suites', []): yield from results(child)


def page_of(title):
    """The port a page was served on, which is its number: `keyboard walk of http://192.168.1.108:18626/` is 18626."""
    found = re.search(r':(\d+)(?:/|$)', title)
    return int(found.group(1)) if found else None


def reading(title, project, result):
    """What one page reading says of its walk and its speech, or None for a result that is no walk (a field test, a result with no speech)."""
    walk, spoken = attachment(result, 'test-walk.json'), attachment(result, 'predicted-nvda-speech.json')
    if walk is None or spoken is None: return None
    speech = spoken.get('predictedSpeech', [])
    focus = [s for s in speech if s.get('cause') == 'focus']
    lost = sum(l.get('byKind', {}).get('focusin', 0) for l in spoken.get('lostEvents', []))
    build = ((spoken.get('agreement') or {}).get('chromium')) or None
    stops = walk.get('stops', [])
    return {'page': page_of(title), 'title': title, 'project': project, 'build': build, 'stops': len(stops), 'moves': len({stop for stop in stops if stop}), 'focus': len(focus),
            'fromPage': sum(1 for s in focus if s.get('focusGeometry') is not None), 'lostFocus': lost, 'utterances': len(speech), 'status': result.get('status'),
            'id': hashlib.sha256(json.dumps(spoken, sort_keys=True).encode()).hexdigest()}


def is_silent(r):
    """Many distinct stops, and focus utterances plus lost focus moves under half of them."""
    return r['moves'] >= MOST_MOVES and r['focus'] + r['lostFocus'] < TOLD_SHARE * r['moves']


def silent_readings(path, seen=None):
    """The readings of one report that have the shape, and how many readings it holds that were already in `seen` (a set of reading ids that it adds to)."""
    seen = set() if seen is None else seen
    with open(path) as f: report = json.load(f)
    found, repeats, read = [], 0, 0
    for suite in report.get('suites', []):
        for title, project, result in results(suite):
            r = reading(title, project, result)
            if r is None: continue
            if r['id'] in seen: repeats += 1; continue
            seen.add(r['id']); read += 1
            if is_silent(r): found.append(dict(r, report=path))
    return found, read, repeats


COLUMNS = ('report', 'page', 'build', 'stops', 'moves', 'focus', 'fromPage', 'lostFocus', 'utterances', 'status')


def table(rows):
    lines = ['\t'.join(COLUMNS)]
    for r in rows: lines.append('\t'.join(str(r[c]) if r[c] is not None else '-' for c in COLUMNS))
    return '\n'.join(lines)


def main(paths, out=sys.stdout):
    seen, rows, read, repeats = set(), [], 0, 0
    for path in paths:
        found, n, again = silent_readings(path, seen)
        rows += found; read += n; repeats += again
    print(table(rows), file=out)
    print(f'# {len(rows)} of {read} page readings have {MOST_MOVES} or more distinct stops and fewer than half told or lost ({repeats} more were copies of a reading already counted)', file=out)
    return rows


if __name__ == '__main__':
    if len(sys.argv) < 2: sys.exit(__doc__)
    main(sys.argv[1:])
