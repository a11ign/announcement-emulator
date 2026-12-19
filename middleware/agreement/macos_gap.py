"""A11-741: split the macOS-live misses of a production exam into page drift, platform and the rest. Measurement only: nothing here changes Foresay.

    python3 macos_gap.py chain  --pages <frozen-pages.json> --reading ID=<units.jsonl> [--reading ...] [--out units.json]   2 or 4 scored readings, in chain order; the last is the one whose misses are split
    python3 macos_gap.py repeat --pages <pages.json> --first <units.jsonl@round> --second <units.jsonl@round>                                two readings of one side, apart in time: the units that turn between them
    python3 macos_gap.py spread --work <score/macos/work/held-out> --build <chromium build> [--out spread.json]               the figure against each of the fleet's two runs, by page
    python3 macos_gap.py digest <recording.jsonl>... --out <digest.json> [--pages <pages.json>]                                                      a recording's last full tree of each page, as counts and hashes
    python3 macos_gap.py tree-diff <digest.json> <digest.json> [--out diff.json]                                               what two digests of the same pages hold only on one side

A unit is (build, page, channel, place): the fleet's own, so every reading scored against the same fleet records names the same units. `units.jsonl` is `units/build_units.py`'s. A frozen page is named by the
address it is read from, and `--pages` says which live page that is. Only counts and 12-digit hashes leave a recording (ADR 0047): no page text, speech or tree is written by this file."""
import argparse, collections, hashlib, json, sys

CAUSES = ('already missed on Linux frozen', 'viewport (harness)', 'page drift', 'platform', 'page drift or platform (not separated)', 'flip-flop', 'not judged on an earlier reading')
HASH_DIGITS = 12


def load_json(path):
    with open(path, encoding='utf-8') as f: return json.load(f)


def live_addresses(pages):
    """{the address a page is read from: the live address}; a live address names itself."""
    named = {}
    for page in pages['sample']:
        live = page.get('live') or page.get('address') or page['url']
        named[page.get('address') or page['url']] = live; named[page.get('url') or live] = live; named[live] = live
    return named


def read_units(path, named, side=None):
    """{(build, live address, channel, i): 'agree' | 'miss'} of the units a reading's figure holds, with each miss's class and the page's fleet state kept in `detail`."""
    states, detail = {}, {}
    with open(path, encoding='utf-8') as f:
        for line in f:
            row = json.loads(line)
            if not row.get('in_figure') or (side and row.get('round') != side): continue
            key = (row['build'], named.get(row['address'], row['address']), row['channel'], row['i'])
            states[key] = row['verdict']
            detail[key] = {'class': row.get('class'), 'whose': row.get('whose')}
    return states, detail


def read_reading(spec, named):
    """A reading's units: `units.jsonl@round`, or several of them joined by `+` for one reading made twice, which counts a unit as agreed only where every one of them agrees (and leaves out a unit one of them left out)."""
    parts = [read_units(path, named, side) for path, side in (part.partition('@')[::2] for part in spec.split('+'))]
    states, detail = {}, parts[0][1]
    for key in parts[0][0]:
        if all(key in part[0] for part in parts): states[key] = 'agree' if all(part[0][key] == 'agree' for part in parts) else 'miss'
    return states, detail


def classify(sequence):
    """The cause of a miss in the last reading, from the verdicts of the readings before it, in chain order (None: the unit is in no figure of that reading).
    The first link at which the unit turns from agreed to missed names the cause; a unit that goes from missed back to agreed on the way is a flip-flop (the noise of the method)."""
    *before, last = sequence
    if last != 'miss': raise ValueError('only a miss has a cause')
    if any(a == 'miss' and 'agree' in before[i + 1:] for i, a in enumerate(before)): return 'flip-flop'
    if before and before[0] is None: return 'not judged on an earlier reading'
    names = {1: ('already missed on Linux frozen', 'page drift or platform (not separated)'),
             3: ('already missed on Linux frozen', 'viewport (harness)', 'page drift', 'platform')}[len(before)]
    if before[0] == 'miss': return names[0]
    for link, state in enumerate(before[1:], start=1):
        if state is None: return 'not judged on an earlier reading'
        if state == 'miss': return names[link]
    return names[-1]


def chain(pages, readings):
    """{build: {...}} of the last reading's misses by cause and by page, and the figures of every reading."""
    named = live_addresses(pages)
    loaded = [(name, *read_reading(path, named)) for name, path in readings]
    target_states = loaded[-1][1]
    out = {}
    for build in sorted({key[0] for key in target_states}):
        by_cause, by_page, by_class = collections.Counter(), collections.defaultdict(collections.Counter), collections.defaultdict(collections.Counter)
        agreed = units = 0
        for key, state in sorted(target_states.items()):
            if key[0] != build: continue
            units += 1
            if state == 'agree': agreed += 1; continue
            cause = classify([states.get(key) for _, states, _ in loaded])
            by_cause[cause] += 1; by_page[key[1]][cause] += 1
            if cause == 'already missed on Linux frozen': by_class[key[1]][loaded[0][2][key]['whose'] or 'none'] += 1
        figures = {name: {'agreed': sum(1 for k, s in states.items() if k[0] == build and s == 'agree'), 'units': sum(1 for k in states if k[0] == build)} for name, states, _ in loaded}
        out[build] = {'units': units, 'agreed': agreed, 'misses': units - agreed, 'byCause': {c: by_cause[c] for c in CAUSES if by_cause[c]},
                      'byPage': {page: dict(counts) for page, counts in sorted(by_page.items())}, 'readings': figures,
                      'alreadyMissedWhose': {page: dict(counts) for page, counts in sorted(by_class.items())}}
    return out


def repeat(pages, first, second):
    """Two readings of the same side, made apart in time: how many units of the first's figure each says the same of, and the units that turn. `second_only` of a build is the drift of the live page between the two, and the noise of the method."""
    named = live_addresses(pages)
    a, _ = read_units(*first[:1], named, *first[1:]); b, _ = read_units(*second[:1], named, *second[1:])
    out = {}
    for build in sorted({k[0] for k in a}):
        both = [k for k in a if k[0] == build and k in b]
        turns = collections.Counter((a[k], b[k]) for k in both)
        out[build] = {'inBoth': len(both), 'agreeAgree': turns[('agree', 'agree')], 'missMiss': turns[('miss', 'miss')], 'agreeThenMiss': turns[('agree', 'miss')], 'missThenAgree': turns[('miss', 'agree')],
                      'onlyInFirst': sum(1 for k in a if k[0] == build and k not in b), 'onlyInSecond': sum(1 for k in b if k[0] == build and k not in a)}
    return out


def estimate_frozen(first, platform_units):
    """The macOS figure on frozen pages cannot be read (a runner cannot reach the copies). Its estimate: the Linux frozen reading's figure with the units the platform costs taken off. Derived, not read."""
    return {'agreed': first['agreed'] - platform_units, 'units': first['units'], 'estimate': True}


def spread(work, build):
    """The macOS reading's figure against the fleet's first run and against its second, by page, and the figure of the pages both runs compared."""
    runs = {}
    for name, folder in (('first', 'devtools-macos'), ('second', 'devtools-macos-second')):
        pages = collections.defaultdict(lambda: [0, 0])
        for row in load_json(f'{work}/{build}/{folder}/agreement.json')['rows']:
            if row['kind'] != 'fleet-vs-passive': continue
            pages[row['address']][1] += 1; pages[row['address']][0] += bool(row['ok'])
        runs[name] = pages
    both = sorted(set(runs['first']) & set(runs['second']))
    total = lambda pages, names: [sum(pages[n][0] for n in names if n in pages), sum(pages[n][1] for n in names if n in pages)]
    every = {name: total(runs[name], runs[name]) for name in runs}
    same = {name: total(runs[name], both) for name in runs}
    rate = lambda pair: round(100 * pair[0] / pair[1], 1) if pair[1] else None
    return {'build': build,
            'figure': {name: {'agreed': pair[0], 'units': pair[1], 'percent': rate(pair)} for name, pair in every.items()},
            'pagesCompared': {name: len(runs[name]) for name in runs},
            'pagesInBoth': {'pages': len(both), **{name: {'agreed': pair[0], 'units': pair[1], 'percent': rate(pair)} for name, pair in same.items()}},
            'onlyFirst': {page: runs['first'][page] for page in sorted(set(runs['first']) - set(runs['second']))},
            'onlySecond': {page: runs['second'][page] for page in sorted(set(runs['second']) - set(runs['first']))},
            'byPage': {page: {name: runs[name].get(page) for name in runs} for page in sorted(set(runs['first']) | set(runs['second']))},
            'movedPoints': round(rate(every['second']) - rate(every['first']), 1)}


def sha(text): return hashlib.sha256(text.encode('utf-8', 'surrogatepass')).hexdigest()[:HASH_DIGITS]      # a page's name may hold a lone surrogate


def node_hash(role, name): return sha(f'{role}|{name}')


def name_hash(text): return sha(' '.join(str(text).lower().split()))


def digest(recordings, named=None):
    """For each page a recording read, its last full tree: the node count, the hash of each node's `role|name` (sorted), the hashes of the names, and what the recording says of the window."""
    last, named = {}, named or {}
    for path in recordings:
        with open(path, encoding='utf-8') as f:
            for line in f:
                if '"k":"snap"' not in line[:20]: continue
                try: body = json.loads(line)['body']      # a worker killed part way leaves a last line that is not whole
                except (ValueError, KeyError): continue
                if body.get('kind') != 'snap' or not body.get('nodes') or 'url' not in body: continue
                last[named.get(body['url'], body['url'])] = body
    pages = {}
    for url, body in sorted(last.items()):
        nodes, view = body['nodes'], body.get('viewport') or {}
        extent = max(((n.get('unclippedLocation') or {}).get('top') or 0) + ((n.get('unclippedLocation') or {}).get('height') or 0) for n in nodes) if nodes else 0
        pages[url] = {'nodes': len(nodes), 'hashes': sorted(node_hash(n.get('role', ''), n.get('name', '')) for n in nodes),
                      'names': sorted({name_hash(n['name']) for n in nodes if n.get('name')}),
                      'window': [view.get('clientWidth'), view.get('clientHeight')], 'scrollExtent': round(extent)}
    return pages


def tree_diff(left, right):
    """By page: the nodes only the left tree holds and only the right tree holds, as multisets of `role|name` hashes. Counts only."""
    out = {}
    for url in sorted(set(left) & set(right)):
        a, b = collections.Counter(left[url]['hashes']), collections.Counter(right[url]['hashes'])
        out[url] = {'left': left[url]['nodes'], 'right': right[url]['nodes'], 'onlyLeft': sum((a - b).values()), 'onlyRight': sum((b - a).values()), 'same': sum((a & b).values()),
                    'window': [left[url]['window'], right[url]['window']], 'scrollExtent': [left[url]['scrollExtent'], right[url]['scrollExtent']]}
    return out


def emit(result, out):
    text = json.dumps(result, indent=1, sort_keys=False) + '\n'
    if out:
        with open(out, 'w', encoding='utf-8') as f: f.write(text)
    else: sys.stdout.write(text)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0]); sub = ap.add_subparsers(dest='command', required=True)
    c = sub.add_parser('chain'); c.add_argument('--pages', required=True); c.add_argument('--reading', action='append', required=True, help='ID=units.jsonl@round (frozen, live or macos: the round the reading is scored in); a reading made twice is two of them joined by +, agreed only where both agree'); c.add_argument('--out')
    r = sub.add_parser('repeat'); r.add_argument('--pages', required=True); r.add_argument('--first', required=True, help='units.jsonl@round'); r.add_argument('--second', required=True, help='units.jsonl@round'); r.add_argument('--out')
    s = sub.add_parser('spread'); s.add_argument('--work', required=True); s.add_argument('--build', required=True); s.add_argument('--out')
    d = sub.add_parser('digest'); d.add_argument('recordings', nargs='+'); d.add_argument('--out', required=True); d.add_argument('--pages', help='a pages file: a page read from its `url` or `address` is named by its live address')
    t = sub.add_parser('tree-diff'); t.add_argument('left'); t.add_argument('right'); t.add_argument('--out')
    args = ap.parse_args(argv)
    if args.command == 'chain':
        readings = [tuple(r.split('=', 1)) for r in args.reading]
        if len(readings) not in (2, 4): ap.error('2 readings (Linux frozen, macOS) or 4 (Linux frozen at the records\' viewport, Linux frozen at the default, Linux live, macOS live)')
        emit(chain(load_json(args.pages), readings), args.out)
    elif args.command == 'repeat': emit(repeat(load_json(args.pages), args.first.split('@', 1), args.second.split('@', 1)), args.out)
    elif args.command == 'spread': emit(spread(args.work, args.build), args.out)
    elif args.command == 'digest': emit(digest(args.recordings, live_addresses(load_json(args.pages)) if args.pages else None), args.out)
    else: emit(tree_diff(load_json(args.left), load_json(args.right)), args.out)


if __name__ == '__main__': main()
