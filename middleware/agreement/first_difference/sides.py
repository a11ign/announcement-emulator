"""Reads the two readers: the box's fetched capture, and of the pass its table of units and its recording. No NVDA."""
import glob, json, os, subprocess

import measure
from box_tree import __main__ as box_command
from box_tree import markup
from box_tree import record as records

from first_difference import match, walk

STOP_CHANNELS = (box_command.STOPS,)


class Refused(Exception):
    """What was asked cannot be done: the message says why."""


def version(build): return [int(n) for n in build.split('.')]


def readings_of(pass_dir):
    """(the folder of the pass's recordings, that of the reading whose words its table holds): one folder but for a replay. As `why.py` finds them. `why.py` itself is not imported: it loads the whole table's builder, which the bundle's Python cannot."""
    try:
        with open(os.path.join(pass_dir, 'pass.json'), encoding='utf-8') as f: told = json.load(f)
        return told.get('recordings') or told['readings'], told.get('readings') or told['recordings']
    except (OSError, ValueError, KeyError) as e: raise Refused(f'{pass_dir} has no pass.json that names its readings: {e!r}') from None


def captures(path):
    """{port: (capture file, its content)} of a capture file, a job folder, or a folder of job folders; the last job's capture of each page."""
    if os.path.isfile(path): files = [path]
    else:
        manifests = sorted(m for depth in ('', '*', os.path.join('*', '*')) for m in glob.glob(os.path.join(path, depth, 'manifest.json')))
        if not manifests: raise Refused(f'{path} is no capture and holds no job (no manifest.json)')
        files = []
        for manifest in manifests:
            with open(manifest, encoding='utf-8') as f: files += [os.path.join(os.path.dirname(manifest), entry['file']) for entry in json.load(f)['captures'] if entry.get('file')]
    found = {}
    for file in files:
        with open(file, encoding='utf-8') as f: body = json.load(f)
        port = box_command.port_of((body.get('capture') or {}).get('url'))
        if port: found[port] = (file, body)
    return found


def build_of(rows, body, asked=None):
    """The build of the pass to read the capture against: `asked`, else the one whose major version is nearest the capture's browser."""
    builds = sorted({row['build'] for row in rows}, key=version)
    if asked:
        if asked not in builds: raise Refused(f'the pass holds no unit of build {asked} on this page')
        return asked
    browser = str(((body.get('capture') or {}).get('environment') or {}).get('browserVersion') or '0').split('.')[0]
    major = int(browser) if browser.isdigit() else 0
    return min(builds, key=lambda build: abs(version(build)[0] - major))


def spoken_at(readings, build, port, channel, place):
    """The record of the pass's report that said the `place`-th phrase of the walk's `channel`, which holds the page's time `t` and the element; None where there is none."""
    address = f':{port}/'
    for path in sorted(glob.glob(os.path.join(readings, build, 'batches', '*', 'report.json'))):
        with open(path, encoding='utf-8') as f: predictions = measure.passive_predictions(json.load(f))
        for url, prediction in predictions.items():
            if address not in url: continue
            speech = prediction['predictedSpeech']
            # As units/build_units.py `predicted_lists`: which record is which unit is measure's to say, asked over records whose words are their own places.
            numbered = {**prediction, 'predictedSpeech': [{**record, 'text': n, 'repeatFocus': n} for n, record in enumerate(speech)]}
            places_of = measure.passive_channels(numbered)[0][channel]
            if place is None or place >= len(places_of): return None
            return _timed(os.path.dirname(path), url, prediction, speech[places_of[place]])
    return None


def _timed(batch, url, prediction, spoken):
    """`spoken` with the page's time `t`: the report counts `atMs` from the walk's start, and the batch's records hold the load's own `t`."""
    load = next(s for s in prediction['predictedSpeech'] if s['cause'] == 'load')
    for path in sorted(glob.glob(os.path.join(batch, 'records-*.json'))):
        with open(path, encoding='utf-8') as f: records_ = json.load(f)
        start = next((r['t'] for r in records_ if r.get('url') == url and r.get('cause') == 'load' and r.get('node', {}).get('uid') == load['node']['uid']), None)
        if start is not None: return {**spoken, 't': start - load['atMs'] + spoken['atMs']}
    return None


def our_tree(readings, build, port, spoken=None):
    """(the tree, the recording it is of, which tree): the page's last tree in the pass's recording; with `spoken`, a record of the report, the last one of its time or before with the focus on its element."""
    address = f':{port}/'
    uid = ((spoken or {}).get('node') or {}).get('uid')
    for path in sorted(glob.glob(os.path.join(readings, build, 'batches', '*', 'recording-*.jsonl.gz'))):
        last = focused = None
        # As box_tree/__main__.py does: `zcat` and `grep` pick the page's rows out of gigabytes.
        with subprocess.Popen(['zcat', path], stdout=subprocess.PIPE) as rows, subprocess.Popen(['grep', '-a', '-F', address], stdin=rows.stdout, stdout=subprocess.PIPE) as held:
            for line in held.stdout:
                if not line.startswith(b'{"k":"snap"'): continue
                body = json.loads(line)['body']
                if box_command.port_of(body.get('url')) != port or (spoken and body['t'] > spoken['t']): continue
                last = body
                if spoken and any(n['ix'] == body.get('focusIx') and n.get('uid') == uid for n in body['nodes']): focused = body
        if rows.returncode: raise Refused(f'{path}: could not be read')
        if focused is not None: return focused, path, f"tree of {focused['t']}, focused on the element Foresay spoke at {spoken['t']}"
        if last is not None: return last, path, f"tree of {last['t']}, the last before Foresay spoke at {spoken['t']}" if spoken else 'last tree'
    return None, None, None


def _answers(root):
    """{control ID: what Foresay's tree answers of the element, in the shape of the box's focus object}."""
    found = {}

    def add(pn):
        answer = {'ia2Role': pn.ia2_role(), 'msaaStates': pn.msaa_state(), 'ia2States': pn.ia2_state(), 'attributes': {k: str(v) for k, v in pn.ia2_attrs().items()}, 'name': pn.name()}
        answer.update(value=pn.value(), description=pn.raw.get('description'), text={'text': pn.hypertext()})
        where = pn.raw.get('location')
        if where: answer['location'] = [where.get('x', where.get('left')), where.get('y', where.get('top')), where['width'], where['height']]
        found[(markup.HANDLE, pn.unique_id)] = answer
        for kid in pn.kids: add(kid)

    add(root)
    return found


def _read_tree(readings, build, port, spoken):
    """(which recording and tree, the page's address, `match.nodes` of its buffer, its answers) of the tree `our_tree` picks; None where there is none."""
    import standin
    from predictor.nvda import SweepSession
    snapshot, path, which = our_tree(readings, build, port, spoken)
    if snapshot is None: return None
    root = standin.build_platform_tree(SweepSession(snapshot).dump()[0])
    built = standin.Builder(root, markup.HANDLE).build()
    return f'{path} {which}', snapshot.get('url'), match.nodes(built), _answers(root)


def ours_of(rows, unit, table, folders, trees):
    """`walk.Ours` of one unit. `trees` keeps the trees already read."""
    earlier = [row['foresay_text'] for row in sorted(rows, key=lambda r: r['i']) if (row['channel'], row['build']) == (unit['channel'], unit['build']) and row['i'] < unit['i'] and row['foresay_text']]
    readings, reports = folders
    spoken = None
    if unit['channel'] in STOP_CHANNELS and unit.get('foresay_index') is not None:
        spoken = spoken_at(reports, unit['build'], unit['port'], unit['channel'], unit['foresay_index'])
        # Another tree than the one Foresay read at that stop could call a place equal that was not.
        if spoken is None: return walk.Ours(table, unit=unit, earlier=earlier, lacks="which tree Foresay read at that stop: the pass's report does not say")
    key = (unit['build'], unit['port'], spoken and spoken['t'])
    if key not in trees: trees[key] = _read_tree(readings, unit['build'], unit['port'], spoken)
    if trees[key] is None: return walk.Ours(table, unit=unit, earlier=earlier, lacks="no tree of the page in Foresay's recording")
    source, address, nodes, answers = trees[key]
    return walk.Ours(table, tree_source=source, unit=unit, earlier=earlier, address=address, nodes=nodes, answers=answers)


def _target(record, key, nodes, buffer, number):
    """The node the words of `key` are of: the focus object where the capture holds it, else the innermost element where the key left the cursor, which the next key's script found it at."""
    if key.focus and 'uniqueID' in key.focus[0]:
        wanted = markup.own_id(key.focus[0]['uniqueID'])
        return next((node for node in nodes if node.element.id[1] == wanted), None)
    after = next((k.before for k in record.keys if k.index == key.index + 1), None)
    if not after or after.get('buffer') != number or after.get('offset') is None: return None
    at = markup.code_point_offset(buffer.all_text(), after['offset'])
    inside = [node for node in nodes if node.element.span[0] <= at < node.element.span[1]]
    return inside[-1] if inside else None


def box_of(file, body, units, unit):
    """(`walk.Box` of one unit, the capture's `records.Record` or None). `units` are the pass's of the page and build."""
    channel, i = unit['channel'], unit['i']
    oracle = box_command.fleet_list(units, channel)
    listed = (measure.fleet_channels(body) or {}).get(channel)
    place = None if listed is None else box_command.place_of(oracle, listed, i)
    box = walk.Box(file, address=(body.get('capture') or {}).get('url'))
    if place is not None:
        box.words = records.joined([listed[place]])
        box.earlier = [records.joined([x]) for x in listed[:place]]
    try: record = records.read(body)
    except records.NotRecorded as e:
        box.lacks = str(e)
        return box, None
    if box.words is None: return box, record
    box.key = box_command.step_of(record.keys, channel, box.words, listed[:place])
    if box.key is None: return box, record
    box.focus = box.key.focus
    state = box.key.now or box.key.before or {}
    number = state.get('buffer')
    if number not in record.buffers: box.lacks = 'no buffer recorded at that key'; return box, record
    buffer = markup.parse(record.buffers[number])
    box.nodes = match.nodes(buffer)
    box.target = _target(record, box.key, box.nodes, buffer, number)
    return box, record
