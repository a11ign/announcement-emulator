"""A11-972, step 1: every unit the three pages missed in pass owner-9, with the page time each side read its channel, what moves the page, and the cause. Ports, indexes, times and causes only (ADR 0047).

    python3 -I cause_table.py <owner-9 units.jsonl> <records dir> <base only-pages.json>,<...> <after only-pages.json>,<...>

The records dir holds the unpacked fleet records of the three pages. Times are seconds from the capture's `landedOnRequested` (the box) and from the load record to the tree its sweep read (Foresay, `treeAt` less `t`)."""
import collections, glob, json, os, sys

PORTS = (18170, 18514, 18685)
SWEEP_OF = {'landmarks': 'landmark', 'links': 'link', 'formFields': 'formField', 'lists': 'list', 'graphics': 'graphic'}
MOVES = {18170: 'a 4 s timer turns the strip until something scrolls it', 18514: 'the scroll position (no live timer)', 18685: "the walk's own move of the video strip (no live timer)"}
# the causes traced by hand, for the units the two rules do not fix: (port, channel): {index or None for the rest of the channel: cause}
TRACED = {
    (18170, 'graphics'): {3: "not shown: the sweeps' lists differ from the footer on", None: "the strip's slide (A11-942: it rests where it was first scrolled)"},
    (18170, 'links'): {0: "the footer, drawn here by the walk's scroll and not in the boxes' list (A11-942)", None: "the strip's slide (A11-942)"},
    (18170, 'lists'): {None: "the strip's slide (A11-942)"},
    (18170, 'landmarks'): {None: "the search field's text, as sent or as redrawn (A11-942: the page's own variation)"},
    (18170, 'formFields'): {0: "the footer, drawn here by the walk's scroll and not in the boxes' list (A11-942)", None: "the search field's text, as sent or as redrawn (A11-942)"},
    (18170, 'stops'): {None: 'not shown'},
    (18514, 'graphics'): {None: "the scroll position: the boxes swept at the page's end and the walk's sweep is at its top; the end rule that was tried is not in the code (closing.md)"},
    (18514, 'landmarks'): {None: 'not shown'},
    (18514, 'links'): {None: 'not shown'},
    (18685, 'stops'): {None: "not shown: the videos' notices, on different players on each side"},
}


def box_times(records):
    """{(port, channel): [(start, end) of each pass]} of the fleet records: when the box's NVDA read that channel."""
    found = collections.defaultdict(list)
    for path in sorted(glob.glob(os.path.join(records, '**', 'capture-host-*.json'), recursive=True)):
        port = int(os.path.basename(path).split('-')[2])
        marks = json.load(open(path))['capture']['diagnostics']
        at = {event: [m for m in marks if m['event'] == event] for event in ('landedOnRequested', 'sweep', 'walkStartReload', 'focusOrder')}
        since = lambda ms: round((ms - at['landedOnRequested'][0]['atMs']) / 1000)
        for channel, kind in SWEEP_OF.items():
            for sweep in (s for s in at['sweep'] if s['type'] == kind):
                found[port, channel].append((since(sweep['atMs'] - sweep['prevMs'] - sweep['nextMs']), since(sweep['atMs'])))
        if at['walkStartReload'] and at['focusOrder']:
            found[port, 'stops'].append((since(at['walkStartReload'][0]['atMs']), since(at['focusOrder'][0]['atMs'])))
    return found


def tree_times(only_pages):
    """{(port, build): seconds} of the first `load` sweep of each page in the reading an only-pages.json names."""
    readings = json.load(open(only_pages))['after']
    found = {}
    for path in sorted(glob.glob(os.path.join(readings, '*', 'batches', '*', 'records-*.json'))):
        build = path.split(os.sep)[-4]
        for record in json.load(open(path)):
            for port in PORTS:
                if record.get('kind') == 'sweep' and record.get('trigger') == 'load' and f':{port}/' in record.get('url', ''):
                    found.setdefault((port, build), round((record['treeAt'] - record['t']) / 1000, 1))
    return found


def agreed_in(only_pages):
    """A function of a unit of owner-9's misses: whether this reading agrees on it."""
    report = json.load(open(only_pages))
    lost = {(page['port'], build, unit['channel'], unit['i']) for page in report['asked'] for build, sides in page['builds'].items() for unit in sides['lost']}
    return lambda port, build, channel, i: (port, build, channel, i) in lost


def cause(port, channel, i, before, after):
    if all(after) and not all(before):
        return MOVES[port] + ': fixed'
    traced = TRACED.get((port, channel), {None: 'not shown'})
    return traced.get(i, traced.get(None, 'not shown'))


def main(units, records, base, after):
    base, after = base.split(','), after.split(',')
    missed = collections.defaultdict(list)
    for line in open(units):
        unit = json.loads(line)
        if unit['port'] in PORTS and unit['in_figure'] and unit['verdict'] != 'agree':
            missed[unit['port'], unit['channel'], unit['i']].append(unit['build'])
    boxes, trees = box_times(records), tree_times(base[0])
    readings = {'base': [agreed_in(p) for p in base], 'after': [agreed_in(p) for p in after]}
    print('| port | channel | i | box read it, s (pass 1, pass 2) | Foresay tree, s (160, 159) | base agrees | branch agrees | cause |')
    print('|---|---|---|---|---|---|---|---|')
    for (port, channel, i), builds in sorted(missed.items()):
        said = {side: [reading(port, build, channel, i) for build in sorted(builds, reverse=True) for reading in found] for side, found in readings.items()}
        box = ', '.join(f'{start}-{end}' for start, end in boxes[port, channel]) or '-'
        tree = 'its Tab walk' if channel == 'stops' else ', '.join(str(trees.get((port, build), '-')) for build in sorted(builds, reverse=True))
        print(f"| {port} | {channel} | {i} | {box} | {tree} | {sum(said['base'])} of {len(said['base'])} | {sum(said['after'])} of {len(said['after'])} | {cause(port, channel, i, said['base'], said['after'])} |")


if __name__ == '__main__':
    main(*sys.argv[1:])
