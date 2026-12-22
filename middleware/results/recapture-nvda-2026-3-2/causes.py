"""A11-833: every unit a pass left out of the figure, by cause: what README.md's tables are counted from.

    python3 causes.py <dev_loop.sh out dir> <coverage.json> <causes.json>

`coverage.json` is made by `set_aside.py coverage` with one reading named `<build>/<round>` for each agreement.json. `causes.json` holds {"patterns": [...]} as `set_aside.py check` reads it, less the prose: the id says the
kind, then the reason the page's status or the list's stop gives. Counts and page addresses only, never page text (ADR 0047)."""
import collections, glob, json, os, sys

READING = 'devtools-linux'      # never devtools-linux-second: that is the fleet's second capture


def load(path):
    with open(path, encoding='utf-8') as f: return json.load(f)


def agreements(out):
    """{'<build>/<round>': agreement.json} of a pass."""
    found = {}
    for path in sorted(glob.glob(os.path.join(out, 'work', '*', 'held-out', '*', READING, 'agreement.json'))):
        parts = path.split(os.sep)
        found[f'{parts[-3]}/{parts[-5]}'] = load(path)
    return found


def cause_of(kind, channel, status):
    """The id of the cause that left the units of one page, channel and kind out."""
    if kind == 'page-state':
        if status['status'] == 'other page state': return 'page-state: ' + status['reason'].split(';')[0]
        return 'page-state: left open' if any((status.get('leftOpen') or {}).get('fleet') or []) else 'page-state: other'
    if kind == 'unfinished-sweep': return 'unfinished-sweep: ' + stop_of(status, channel)
    return kind


def stop_of(status, channel):
    stops = (status.get('unfinishedSweeps') or {}).get(channel)
    if isinstance(stops, dict): stops = [stops.get('prev'), stops.get('next')]
    named = [s for s in (stops if isinstance(stops, list) else [stops]) if s in ('cap', 'deadline', 'budget')]
    return '+'.join(sorted(set(named))) or 'stop not named'


def patterns(covered, passes):
    match, units = collections.defaultdict(list), collections.defaultdict(collections.Counter)
    for group in covered['groups']:
        cause = cause_of(group['kind'], group['channel'], passes[group['reading']]['status'][group['page']])
        match[cause].append({k: group[k] for k in ('reading', 'page', 'channel', 'kind')})
        units[cause][group['reading']] += group['units']
    return [{'id': c, 'match': match[c], 'units': dict(units[c])} for c in sorted(match, key=lambda c: -sum(units[c].values()))]


def main(argv):
    if len(argv) != 3: sys.exit(__doc__)
    found = patterns(load(argv[1]), agreements(argv[0]))
    with open(argv[2], 'w', encoding='utf-8') as f: json.dump({'patterns': found}, f, indent=1); f.write('\n')
    for p in found:
        for build in sorted({m['reading'].split('/')[0] for m in p['match']}, reverse=True):
            pages = {m['page'] for m in p['match'] if m['reading'].startswith(build + '/')}
            print(f"{build}  {sum(n for r, n in p['units'].items() if r.startswith(build + '/')):6}  {len(pages):3} pages  {p['id']}")


if __name__ == '__main__': main(sys.argv[1:])
