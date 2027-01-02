"""A11-816: how often the clock, and not a step limit, ended a walk in saved readings. Counts and page numbers only, never a page's words (ADR 0047).

    python3 time_stops.py <report.json, records-<i>.json or a replay.py --out file> ...

For each file: its sweeps; the sweeps with a list that ended on `deadline`; the sweeps whose reading of the page ended on `deadline` (`readThrough`, the planned sweep's too); and the sweeps a drain gave up on.
A record made before A11-816 has no `readThrough`. Of those the sweeps of OLD_LIMIT seconds or more are counted: the reading then had that long, so no shorter sweep's reading can have run out.
"""
import base64, json, re, sys

OLD_LIMIT = 60      # seconds the reading before a sweep had until A11-816
ATTACHMENT = 'predicted-nvda-speech.json'      # foresay-playwright/src/format.ts `attachments`
RAN_OUT = "the sweep's time ran out"      # foresay-playwright/src/format.ts `CUT_SHORT_STOPS`
GIVEN_UP = 'the sweeper gave no result within'      # predictor/sweeps.py `sweeps_late`
PORT = re.compile(r':(\d+)/')
HEADINGS = {'list on deadline': 'lists ended on `deadline`', 'reading on deadline': 'readings ended on `deadline`', 'given up': 'given up on by the drain',
            'old and long': f'no `readThrough`, {OLD_LIMIT} s or more'}


def report_tests(report):
    """The middleware's JSON of each test of a Playwright report."""
    suites = list(report.get('suites', []))
    while suites:
        suite = suites.pop(0); suites.extend(suite.get('suites', []))
        for spec in suite.get('specs', []):
            for test in spec.get('tests', []):
                for result in test.get('results', []):
                    for made in result.get('attachments', []):
                        if made.get('name') == ATTACHMENT: yield json.loads(base64.b64decode(made['body']))


def sweeps_of(data):
    """(the sweeps made, the sweeps not made) of a report or of a worker's records, each sweep in one shape: its address, its milliseconds, whether a list and whether a reading ran out, whether it says how its
    reading ended. A replay's output (`replay.py --out`) holds a worker's records."""
    if isinstance(data, dict) and 'records' in data: data = data['records']
    elif isinstance(data, dict) and 'suites' not in data: raise ValueError('neither a Playwright report nor records')
    if isinstance(data, list):
        made = [shape(r, r.get('ms'), any('deadline' in ends for ends in (r.get('stops') or {}).values())) for r in data if r.get('kind') == 'sweep']
        return made, [r for r in data if r.get('kind') == 'sweep-skipped']
    tests = list(report_tests(data))
    made = [shape(s, s.get('runtimeMs'), any(cut['reason'] == RAN_OUT for cut in s.get('cutShort', []))) for test in tests for s in test.get('sweeps', [])]
    return made, [s for test in tests for s in test.get('sweepsNotMade', [])]


def shape(sweep, ms, list_ran_out):
    planned = (sweep.get('planned') or {}).get('walks') or {}
    list_ran_out = list_ran_out or any('deadline' in (walk.get('prevStop'), walk.get('nextStop')) for walk in planned.values())
    readings = [made['readThrough'] for made in (sweep, sweep.get('planned') or {}) if 'readThrough' in made]
    return {'url': sweep.get('url'), 'ms': ms or 0, 'list on deadline': list_ran_out, 'reading on deadline': any(r['stop'] == 'deadline' for r in readings), 'old and long': not readings and (ms or 0) >= OLD_LIMIT * 1000}


def page_of(sweep):
    found = PORT.search(sweep.get('url') or '')
    return int(found.group(1)) if found else None


def counts_of(data):
    """{'sweeps': n, 'longest': seconds, and for each of HEADINGS: (how many, the pages)}."""
    made, not_made = sweeps_of(data)
    found = {name: [s for s in made if s[name]] for name in ('list on deadline', 'reading on deadline', 'old and long')}
    found['given up'] = [s for s in not_made if str(s.get('reason')).startswith(GIVEN_UP)]
    return {'sweeps': len(made), 'longest': max((s['ms'] for s in made), default=0) / 1000,
            **{name: (len(sweeps), sorted({page_of(s) for s in sweeps} - {None})) for name, sweeps in found.items()}}


def line_of(path, counts):
    parts = [f'{counts["sweeps"]} sweeps', f'longest {counts["longest"]:.1f} s']
    for name, heading in HEADINGS.items():
        count, pages = counts[name]
        parts.append(f'{heading}: {count}' + (f' (pages {", ".join(map(str, pages))})' if pages else ''))
    return f'{path}: ' + '; '.join(parts)


def main(argv):
    if not argv: raise SystemExit(__doc__)
    for path in argv:
        with open(path, encoding='utf-8') as f: print(line_of(path, counts_of(json.load(f))))
    return 0


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
