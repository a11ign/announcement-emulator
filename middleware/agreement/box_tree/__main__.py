"""`python3 -m box_tree <job folder>... --port <port> --out <folder> --units <units.jsonl> --recordings <pass dir> [--plans <file>]`

For each page: the swap both ways (`run.py`), the inputs in which the box's tree differs from the tree of our own recording (`inputs.py`), and for each missed unit of the pass what was found and what `sort.py`
makes of it. What it writes holds the pages' words: it stays on the host, and an out folder inside a git checkout is refused (ADR 0047). Run with the bundle's Python and NVDA, as `replay.py` is."""
import argparse, dataclasses, difflib, glob, json, os, subprocess, sys, time, urllib.parse

import box_tree
import measure

from box_tree import inputs, record as records, sort

LIST_CHANNELS = ('headings', 'landmarks', 'formFields', 'graphics', 'links', 'lists', 'frames')
STOPS, FIELD = 'stops', 'field'
NOISE = ('IAccessible2::attribute_class', 'IAccessible2::attribute_id', 'IAccessible2::attribute_text-align', 'IAccessibleAction_showContextMenu')      # read by no rule of NVDA's speech


def inside_checkout(folder):
    path = os.path.realpath(folder)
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


def all_units(path, port):
    """The units of the page in the pass's table, of every build."""
    with open(path, encoding='utf-8') as f:
        rows = (json.loads(line) for line in f)
        return [u for u in rows if str(u['port']) == str(port)]


def pass_units(path, port, build): return [u for u in all_units(path, port) if u['build'] == build]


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
        if rows.returncode: raise SystemExit(f'{path}: could not be read')
        if last is not None: return last      # a page is in one batch
    raise SystemExit(f'{port}: the pass of {build} holds no tree of the page')


def fleet_list(units, channel):
    return [u['fleet_text_1'] for u in sorted((u for u in units if u['channel'] == channel), key=lambda u: u['i'])]


def held_at(channel, i, oracle, listed):
    """Whether unit `i` of `oracle` is matched in `listed`; None where there is no list."""
    missing = list_holds(channel, oracle, listed)
    return None if missing is None or i >= len(oracle) else i not in missing


def list_holds(channel, oracle, listed):
    """The numbers of the pass's units that are not matched in `listed`; None where there is no list."""
    if listed is None: return None
    rows = measure.compare(channel, [records.joined([x]) for x in oracle], [records.joined([x]) for x in listed])
    return [row['i'] for row in rows if not row['ok'] and row['i'] < len(oracle)]


def place_of(oracle, listed, i):
    """The place in the box's list of unit `i` of the pass's list, the two aligned in order; None where the box listed nothing there."""
    ours, box = [records.joined([x]) for x in oracle], [records.joined([x]) for x in listed]
    for operation, i1, i2, j1, j2 in difflib.SequenceMatcher(None, ours, box, autojunk=False).get_opcodes():
        if i1 <= i < i2: return j1 + i - i1 if operation != 'delete' and j1 + i - i1 < j2 else None
    return None


def step_of(keys, channel, words, earlier):
    """The box's key that said `words`: the channel's keys in order, the n-th of them for the n-th of these words in the box's list."""
    spoken = [k for k in keys if k.phrases]
    # The worker's Tab walk reports a stop with `nvda+tab` where the Tab itself said other words, so both keys are asked, the report first.
    if channel == STOPS: spoken = [k for name in ('nvda+tab', 'tab') for k in spoken if k.key == name and k.words == words] or [k for k in spoken if k.key in ('nvda+tab', 'tab')]
    elif channel in records.WALK_KEYS: spoken = [k for k in spoken if k.key in records.WALK_KEYS[channel]]
    else: spoken = [k for k in spoken if k.focus_moved]
    before = [records.joined([x]) for x in earlier].count(words)
    held = [k for k in spoken if k.words == words] or [k for k in spoken if sort.same(k.words, words)]
    return held[min(before, len(held) - 1)] if held else None


@dataclasses.dataclass
class Page:
    """What was found of one page, for each of its missed units to be asked of."""
    record: object              # the box's `records.Record`
    pressed: list               # the swap key by key
    lists: dict                 # the swap's lists
    our_lists: dict             # the lists of our own tree's buffer
    box_lists: dict             # the lists the box's capture holds
    units: list                 # the pass's units of the build
    other_builds: dict          # {(channel, i): what Foresay said of the unit in the other builds}
    compare_at: object          # (step, *words) -> the differences at the element the step said
    deciding: object            # step -> which differing inputs change the words


def unit_row(unit, page):
    channel, i = unit['channel'], unit['i']
    record, pressed, lists, our_lists = page.record, page.pressed, page.lists, page.our_lists
    oracle, listed = fleet_list(page.units, channel), page.box_lists.get(channel)
    pass_words, our_words = records.joined([unit['fleet_text_1']]), records.joined([unit['foresay_text'] or ''])
    place = None if listed is None else place_of(oracle, listed, i)
    box_words = None if place is None else records.joined([listed[place]])
    step = None if box_words is None else step_of(record.keys, channel, box_words, listed[:place])
    said = next((p for p in pressed if step is not None and p.key is step), None)
    swap_words = said.swap if said else None
    about = page.compare_at(step, pass_words, box_words, swap_words, our_words)
    found = sorted({d.name for d in about if not d.derived and d.name not in NOISE})
    other = any(records.joined([t]) == box_words != pass_words for t in page.other_builds.get((channel, i), []) if t)
    held_by_ours = held_at(channel, i, oracle, our_lists.get(channel))
    named = sort.sort_unit(pass_words, box_words, swap_words, our_words, [] if held_by_ours else found, another_tree=other)
    return {'channel': channel, 'i': i, 'pass': pass_words, 'box': box_words, 'swap': swap_words, 'ours': our_words, 'step': step.index if step else None,
            'skipped': said.skipped if said else None, 'boxListHolds': held_at(channel, i, oracle, listed),
            'swapListHolds': held_at(channel, i, oracle, lists.get(channel)), 'swapList': lists.get(channel), 'oursBufferHolds': held_by_ours,
            'differences': [{'role': d.element.role, 'tag': d.element.tag, 'text': d.element.whole[:80], 'name': d.name, 'ours': d.ours, 'box': d.box} for d in about if d.name not in NOISE],
            'decides': page.deciding(step) if step else None, 'inputs': found, 'derived': sorted({d.name for d in about if d.derived}), 'class': named[0], 'kind': named[1]}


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
    if not units: raise SystemExit(f'{port}: the pass has no unit of build {args.build}')
    nodes, _ = SweepSession(our_snapshot(args.recordings, args.build, port)).dump()
    ours = standin.Builder(standin.build_platform_tree(nodes), markup.HANDLE).build()
    boxes, compared_with = {}, {}
    our_lists, _ = run.lists_of_buffer(ours, record.address, plan)

    def differences_on(number):
        if number not in compared_with:
            boxes[number] = markup.parse(record.buffers[number])
            compared_with[number] = inputs.compare(ours, boxes[number])
        return compared_with[number]

    page_buffer = max(record.buffers, key=lambda n: len(record.buffers[n]))     # the last may be of another page, after a probe pressed a link

    def compare_at(step, *words):
        """The differences at the element a step said, on the buffer of that step."""
        state = (step.now or step.before or {}) if step else {}
        number = state.get('buffer') if state.get('buffer') in record.buffers else page_buffer
        found = differences_on(number)
        at = None if state.get('offset') is None else markup.code_point_offset(boxes[number].all_text(), state['offset'])
        return inputs.about(found, *words, at=at)

    def deciding(step):
        """Which inputs, given our value again at the unit, change what Foresay says on the box's buffer: one at a time, then all of them."""
        state = step.now or step.before or {}
        number = state.get('buffer')
        if number not in record.buffers or state.get('offset') is None: return None
        found = differences_on(number)
        at = markup.code_point_offset(boxes[number].all_text(), state['offset'])
        candidates = [d for d in inputs.near(found, at) if d.name not in NOISE]
        plain = run.said_with(record, step)
        decides = []
        for d in candidates:
            said = run.said_with(record, step, inputs.put_back([d]))
            if said != plain: decides.append({'name': d.name, 'role': d.element.role, 'tag': d.element.tag, 'ours': d.ours, 'box': d.box, 'says': said})
        return {'plain': plain, 'allPutBack': run.said_with(record, step, inputs.put_back(candidates)), 'one': decides}

    differences = differences_on(page_buffer)
    other_builds = {}
    for unit in all_units(args.units, port):
        if unit['build'] != args.build: other_builds.setdefault((unit['channel'], unit['i']), []).append(unit['foresay_text'])
    channels = measure.fleet_channels(body) or {}
    found_of_page = Page(record=record, pressed=pressed, lists=lists, our_lists=our_lists, box_lists=channels, units=units, other_builds=other_builds, compare_at=compare_at, deciding=deciding)
    rows = [unit_row(u, found_of_page) for u in missed(units)]
    # Every unit, missed or not: on a page with no misses, what the swap's lists add to the box's.
    whole = {}
    for channel in records.WALK_KEYS:
        oracle = fleet_list(units, channel)
        whole[channel] = {'units': len(oracle), 'boxList': list_holds(channel, oracle, channels.get(channel)), 'swapList': list_holds(channel, oracle, lists.get(channel))}
    keys = [{'step': p.key.index, 'key': p.key.key, 'box': p.key.words, 'swap': p.swap, 'skipped': p.skipped} for p in pressed if p.key.phrases]
    compared = [k for k in keys if k['swap'] is not None]
    return {'port': port, 'units': rows, 'keys': keys, 'errors': errors,
            'summary': {'keys': len(keys), 'compared': len(compared), 'same': sum(k['swap'] == k['box'] for k in compared), 'skipped': len(keys) - len(compared),
                        'elements': len(inputs.elements(boxes[page_buffer])), 'differences': inputs.counts(differences), 'costs': record.costs,
                        'edge': ((manifest.get('pins') or {}).get('pins') or {}).get('fleetVersions', {}).get('edge', {}).get('version'),
                        'capturedAt': record.captured_at, 'swapSeconds': round(time.time() - started, 1), 'whole': whole},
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
