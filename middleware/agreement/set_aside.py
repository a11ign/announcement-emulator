"""A11-824: coverage (the units in the figure of all the fleet's units) and the units set aside, in patterns that account for every one of them.

    python3 set_aside.py coverage <out coverage.json> <reading>=<agreement.json> ...      count each reading's units, in the figure and out of it
    python3 set_aside.py check <exam results dir>                                        set-aside.json against coverage.json

A unit is a row of `agreement.json` whose kind is in `sweep_plans.UNIT_KINDS`; the ones in the figure are `sweep_plans.IN_FIGURE`. `coverage.json` holds counts and page addresses, never page text (ADR 0047): for each reading the units in
the figure, all of them, the agreed ones and the rest by kind and by channel, and under `groups` the units set aside as {reading, page, channel, kind, units}.

`set-aside.json` is `{"patterns": [{"id", "title", "cause", "match": [{reading?, page?, channel?, kind?}], "units": {reading: n}}]}`. A group belongs to a pattern when one of its `match` entries has nothing but the group's own values."""
import collections, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sweep_plans       # noqa: E402

KEYS = ('reading', 'page', 'channel', 'kind')


def count(reading, rows):
    """(the reading's coverage, its set-aside groups) from the rows of its agreement.json."""
    units = [r for r in rows if r['kind'] in sweep_plans.UNIT_KINDS]
    left = [r for r in units if r['kind'] != sweep_plans.IN_FIGURE]
    agreed, all_units = sweep_plans.figure({'rows': rows}, every_unit=True)
    groups = collections.Counter((r['address'], r['channel'], r['kind']) for r in left)
    found = {'inFigure': len(units) - len(left), 'all': all_units, 'agreed': agreed,
             'byKind': dict(sorted(collections.Counter(r['kind'] for r in left).items())), 'byChannel': dict(sorted(collections.Counter(r['channel'] for r in left).items()))}
    return found, [{'reading': reading, 'page': page, 'channel': channel, 'kind': kind, 'units': n} for (page, channel, kind), n in sorted(groups.items())]


def coverage(readings):
    """coverage.json from {reading: rows}."""
    found, groups = {}, []
    for reading, rows in readings.items():
        found[reading], more = count(reading, rows)
        groups += more
    return {'readings': found, 'groups': groups}


def matches(pattern, group):
    return any(rule and set(rule) <= set(KEYS) and all(group[key] == value for key, value in rule.items()) for rule in pattern['match'])


def problems(covered, patterns):
    """Why set-aside.json does not account for coverage.json: a group in no pattern or in two, a pattern whose units are not its groups', or patterns that do not add up to all units minus the units in the figure."""
    found, sums = [], collections.defaultdict(collections.Counter)
    for group in covered['groups']:
        holders = [p['id'] for p in patterns if matches(p, group)]
        if len(holders) != 1: found.append(f"{' '.join(group[k] for k in KEYS)} is in {len(holders)} patterns {holders}")
        for holder in holders: sums[holder][group['reading']] += group['units']
    for p in patterns:
        if p['units'] != dict(sums[p['id']]): found.append(f"pattern {p['id']} says {p['units']} units and its groups hold {dict(sums[p['id']])}")
    for reading, counts in covered['readings'].items():
        stated = sum(p['units'].get(reading, 0) for p in patterns)
        if stated != counts['all'] - counts['inFigure']: found.append(f"{reading}: the patterns hold {stated} units, not {counts['all']} - {counts['inFigure']}")
    return found


def load(path):
    with open(path, encoding='utf-8') as f: return json.load(f)


def coverage_command(out, pairs):
    found = coverage({name: load(path)['rows'] for name, path in (pair.split('=', 1) for pair in pairs)})
    with open(out, 'w', encoding='utf-8') as f: json.dump(found, f, indent=1); f.write('\n')
    for name, c in found['readings'].items():
        print(f"{name}: {c['inFigure']} of {c['all']} units in the figure ({100 * c['inFigure'] / c['all']:.1f}%), {c['agreed']} agreed ({100 * c['agreed'] / c['all']:.1f}% with every unit left out counted as missed)")
    return 0


def check_command(folder):
    covered = load(os.path.join(folder, 'coverage.json'))
    found = problems(covered, load(os.path.join(folder, 'set-aside.json'))['patterns'])
    print('\n'.join(found) if found else 'ok: ' + ', '.join(f"{name} {c['all'] - c['inFigure']} units set aside, each in one pattern" for name, c in covered['readings'].items()))
    return 1 if found else 0


def main(argv):
    if len(argv) >= 3 and argv[0] == 'coverage': return coverage_command(argv[1], argv[2:])
    if len(argv) == 2 and argv[0] == 'check': return check_command(argv[1])
    print(__doc__, file=sys.stderr)
    return 2


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
