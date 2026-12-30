"""`python3 -m box_tree <job folder>... --port <port> --out <folder> --units <units.jsonl> --recordings <pass dir> [--plans <file>]`

For each page: the swap both ways (`run.py`), the inputs in which the box's tree differs from the tree of our own recording (`inputs.py`), and for each missed unit of the pass what was found and what `sort.py`
makes of it. What it writes holds the pages' words: it stays on the host, and an out folder inside a git checkout is refused (ADR 0047). Run with the bundle's Python and NVDA, as `replay.py` is."""
import argparse, glob, json, os, subprocess, sys, time, urllib.parse

import box_tree
import measure

from box_tree import inputs, record as records, sort

LIST_CHANNELS = ('headings', 'landmarks', 'formFields', 'graphics', 'links', 'lists', 'frames')
STOPS, FIELD = 'stops', 'field'


def inside_checkout(folder):
    path = os.path.abspath(folder)
    while True:
        if os.path.exists(os.path.join(path, '.git')): return True
        if os.path.dirname(path) == path: return False
        path = os.path.dirname(path)


def port_of(url): return urllib.parse.urlsplit(url or '').port


def captures(folders, port):
    """[(manifest, capture file's content)] of the page at `port`, in the order the jobs were submitted."""
    found = []
    for folder in sorted(folders):
        with open(os.path.join(folder, 'manifest.json'), encoding='utf-8') as f: manifest = json.load(f)
        for entry in manifest['captures']:
            if port_of(entry.get('page')) != port or not entry.get('file'): continue
            with open(os.path.join(folder, entry['file']), encoding='utf-8') as f: found.append((manifest, json.load(f)))
    return found


def pass_units(path, port, build):
    """The units of the page in the pass's table, of one build."""
    with open(path, encoding='utf-8') as f:
        rows = (json.loads(line) for line in f)
        return [u for u in rows if str(u['port']) == str(port) and u['build'] == build]


def missed(units): return [u for u in units if u['verdict'] != 'agree' and u['in_figure']]


def our_snapshot(pass_dir, build, port):
    """The last tree of the page that the pass's recording of this build holds."""
    address = f':{port}/'
    for path in sorted(glob.glob(os.path.join(pass_dir, build, 'batches', '*', 'recording-*.jsonl.gz'))):
        # These files are gigabytes of rows: `zcat` and `grep` pick out the page's in a fraction of the time Python takes to.
        with subprocess.Popen(['zcat', path], stdout=subprocess.PIPE) as rows, subprocess.Popen(['grep', '-a', '-F', address], stdin=rows.stdout, stdout=subprocess.PIPE) as held:
            last = None
            for line in held.stdout:
                if not line.startswith(b'{"k":"snap"'): continue
                body = json.loads(line)['body']
                if port_of(body.get('url')) == port: last = body
        if last is not None: return last      # a page is in one batch
    return None


def fleet_list(units, channel):
    return [u['fleet_text_1'] for u in sorted((u for u in units if u['channel'] == channel), key=lambda u: u['i'])]


def held_at(channel, i, oracle, listed):
    """Whether unit `i` of `oracle` is matched in `listed`, as the measure matches the channel; None where there is no list."""
    if listed is None: return None
    rows = measure.compare(channel, [records.joined([x]) for x in oracle], [records.joined([x]) for x in listed])
    return next((row['ok'] for row in rows if row['i'] == i), None)


def step_of(record, unit):
    """The box's key that said the unit's element: of the keys that read this channel, one that said the pass's words; for a Tab stop with none, the stop of that number."""
    from box_tree import run
    channel, words = unit['channel'], records.joined([unit['fleet_text_1']])
    if channel == STOPS: keys = [k for k in record.keys if k.key == 'tab']
    elif channel in run.WALK_KEYS: keys = [k for k in record.keys if k.key in run.WALK_KEYS[channel]]
    else: keys = [k for k in record.keys if k.focus_moved]
    exact = [k for k in keys if k.words == words]
    close = exact or [k for k in keys if sort.same(k.words, words)]
    if channel == STOPS:
        if close: return min(close, key=lambda k: abs(keys.index(k) - unit['i']))
        return keys[unit['i']] if unit['i'] < len(keys) else None
    return close[0] if close else None


def unit_row(unit, record, pressed, lists, box_lists, units, differences):
    step = step_of(record, unit)
    said = next((p for p in pressed if step is not None and p.key is step), None)
    channel, i = unit['channel'], unit['i']
    oracle = fleet_list(units, channel)
    box_words = step.words if step else None
    swap_words = said.swap if said else None
    pass_words, our_words = records.joined([unit['fleet_text_1']]), records.joined([unit['foresay_text'] or ''])
    about = inputs.about(differences, pass_words, box_words, swap_words, our_words)
    found = sorted({d.name for d in about if not d.derived})
    named = sort.sort_unit(pass_words, box_words, swap_words, our_words, found)
    return {'channel': channel, 'i': i, 'pass': pass_words, 'box': box_words, 'swap': swap_words, 'ours': our_words, 'step': step.index if step else None,
            'skipped': said.skipped if said else None, 'boxListHolds': held_at(channel, i, oracle, box_lists.get(channel)),
            'swapListHolds': held_at(channel, i, oracle, lists.get(channel)), 'swapList': lists.get(channel),
            'inputs': found, 'derived': sorted({d.name for d in about if d.derived}), 'class': named[0], 'kind': named[1]}


def page(args, port):
    from box_tree import markup, run
    import standin
    from predictor.nvda import SweepSession

    found = captures(args.jobs, port)
    if not found: raise SystemExit(f'{port}: no capture')
    manifest, body = found[-1]
    record = records.read(body)
    started = time.time()
    pressed = run.key_by_key(record)
    plans = {}
    if args.plans:
        with open(args.plans, encoding='utf-8') as f: plans = json.load(f)
    plan = next((p for address, p in plans.items() if port_of(address) == port), None)
    lists, errors = run.whole_lists(record, plan=plan)
    units = pass_units(args.units, port, args.build)
    snapshot = our_snapshot(args.recordings, args.build, port)
    last = record.buffers[max(record.buffers)]
    nodes, _ = SweepSession(snapshot).dump()
    ours = standin.Builder(standin.build_platform_tree(nodes), markup.HANDLE).build()
    differences = inputs.compare(ours, markup.parse(last))
    channels = measure.fleet_channels(body) or {}
    rows = [unit_row(u, record, pressed, lists, channels, units, differences) for u in missed(units)]
    keys = [{'step': p.key.index, 'key': p.key.key, 'box': p.key.words, 'swap': p.swap, 'skipped': p.skipped} for p in pressed]
    compared = [k for k in keys if k['swap'] is not None]
    return {'port': port, 'units': rows, 'keys': keys, 'errors': errors,
            'summary': {'keys': len(keys), 'compared': len(compared), 'same': sum(k['swap'] == k['box'] for k in compared), 'skipped': len(keys) - len(compared),
                        'elements': len(inputs.elements(markup.parse(last))), 'differences': inputs.counts(differences), 'costs': record.costs,
                        'edge': ((manifest.get('pins') or {}).get('pins') or {}).get('fleetVersions', {}).get('edge', {}).get('version'),
                        'capturedAt': record.captured_at, 'swapSeconds': round(time.time() - started, 1)},
            'differences': [{'role': d.element.role, 'tag': d.element.tag, 'text': d.element.whole[:200], 'name': d.name, 'ours': d.ours, 'box': d.box} for d in differences]}


def main(argv):
    parser = argparse.ArgumentParser(prog='python3 -m box_tree')
    parser.add_argument('jobs', nargs='+', help='folders of fetched fleet jobs')
    parser.add_argument('--port', type=int, action='append', required=True)
    parser.add_argument('--out', required=True)
    parser.add_argument('--units', required=True, help="the pass's units.jsonl")
    parser.add_argument('--recordings', required=True, help="the pass's readings folder")
    parser.add_argument('--build', default='159.0.8154.6')
    parser.add_argument('--plans', help="the pass's sweep-plans.json")
    args = parser.parse_args(argv)
    if inside_checkout(args.out): raise SystemExit(f'{args.out} is inside a git checkout: what is written holds page text (ADR 0047)')
    args.jobs, args.units, args.recordings, args.out = [os.path.abspath(j) for j in args.jobs], os.path.abspath(args.units), os.path.abspath(args.recordings), os.path.abspath(args.out)
    args.plans = args.plans and os.path.abspath(args.plans)      # NVDA's boot changes the working directory
    from predictor.nvda import boot_nvda
    boot_nvda()
    os.makedirs(args.out, mode=0o700, exist_ok=True)
    for port in args.port:
        result = page(args, port)
        with open(os.open(os.path.join(args.out, f'{port}.json'), os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600), 'w', encoding='utf-8') as f: json.dump(result, f, indent=1)
        summary = result['summary']
        print(f"{port}: {summary['compared']} keys run, {summary['same']} as the box said, {summary['skipped']} not run; {len(result['units'])} missed units: "
              + ', '.join(f"{u['channel']} {u['i']} {u['class']}" for u in result['units']))


if __name__ == '__main__': main(sys.argv[1:])
