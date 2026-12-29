"""A11-1034: the pages on which changed code can answer differently, for `compare_replays.py --changed`.

What changed is told function by function, from the two sides' syntax trees. `NEEDS` says what a page must hold for a function to matter, and what a page holds is read from the bytes of its recording's rows, with no
tree parsed. Where a change is not in `NEEDS`, nothing is picked: a page picked by guess would look like proof.

    python3 changed_pages.py <recording> <records.json>      what each page of one recording holds, as JSON: what `pages_of` runs, one for each recording, side by side

Recordings hold third parties' words: what is printed and kept here is ports, the names of `HOLDS` and counts.
"""
import ast, collections, gzip, json, os, re, subprocess, sys, tempfile, urllib.parse

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import elastic_pool                # noqa: E402
import miss_groups as mg           # noqa: E402
import replay_pass as rp           # noqa: E402
from bundle_store import file_hash      # noqa: E402

PAGES_AT_MOST = 24
RECORDINGS_AT_MOST = 4      # each recording taken from is read and cut, and its worker's session is scanned
FORMAT = 2      # raised when what is kept of a recording changes
RUNTIME = 'middleware/runtime/'
PREDICTOR = f'{RUNTIME}predictor/'

HOLDS = {      # what a page can hold, as the output says it
    'alert-node': 'a node with the role alert in a tree', 'alert-event': 'an alert event', 'live-event': 'a live region event', 'dialog-node': 'a dialog in a tree', 'dialog-event': 'a report of an open dialog',
    'banner': 'a banner in a tree', 'click': 'a node with the click action in a tree', 'scrolled': 'a tree read scrolled down'}


def any_of(*things): return tuple((thing,) for thing in things)


SCROLLED = any_of('scrolled')
BANNER = (('banner', 'scrolled'),)
# What a page must hold for a change to matter: any of the alternatives, each all of its things. A file's `*` is for everything in it, its `()` for every function the file does not name, and a file with neither counts only the functions it names.
NEEDS = {
    PREDICTOR + 'alerts.py': {'*': any_of('alert-node', 'alert-event')},
    PREDICTOR + 'modals.py': {'*': any_of('dialog-node', 'dialog-event')},
    PREDICTOR + 'speaking.py': {'Speaking.speak_live': any_of('live-event', 'alert-event')},
    PREDICTOR + 'scrolling.py': {'()': SCROLLED, **dict.fromkeys(('elements_under', 'redrawn_in', 'kinds_meeting_redrawn', 'redrawn_banner'), BANNER)},
    PREDICTOR + 'page_states.py': {'PageStates.keep_scrolled_trees': SCROLLED, 'PageStates.walked_for': any_of('scrolled', 'dialog-node')},      # it also roots a load at the dialog that holds the focus, with no scroll
    PREDICTOR + 'read_again.py': {'keep_read_actions': any_of('click')},
}
DISPATCHED = re.compile(r'__\w+__|(_get_|_set_|event_|script_)\w+')      # NVDA and Python call these by a name no line of ours says

Change = collections.namedtuple('Change', 'path name what')      # `name` is a function (`Class.method`), else None, and `what` then says which part of the file
Choice = collections.namedtuple('Choice', 'recordings lines')


# ---- what changed

def without_docstrings(tree):
    for node in ast.walk(tree):
        if not isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)) or not node.body: continue
        first = node.body[0]
        if isinstance(first, ast.Expr) and isinstance(first.value, ast.Constant) and isinstance(first.value.value, str): node.body = node.body[1:]
    return tree


def sources_of(node):
    """(the name an import line binds, what it binds it to), for each."""
    if isinstance(node, ast.Import): return [(a.asname or a.name.split('.')[0], a.name if a.asname else a.name.split('.')[0]) for a in node.names]
    return [(a.asname or a.name, f"{'.' * node.level}{node.module or ''} {a.name}") for a in node.names]


def parts_of(source):
    """({function: its syntax tree}, the other statements that run, {name: what imports bind it to}) of a file's text, with no docstring."""
    functions, rest, imports = collections.defaultdict(list), [], collections.defaultdict(set)

    def walk(body, prefix):
        for node in body:
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)): functions[prefix + node.name].append(ast.dump(node))
            elif isinstance(node, ast.ClassDef):
                rest.append((prefix + node.name, [ast.dump(part) for part in (*node.bases, *node.keywords, *node.decorator_list)]))
                walk(node.body, f'{prefix}{node.name}.')
            elif isinstance(node, (ast.Import, ast.ImportFrom)):
                for name, what in sources_of(node): imports[prefix + name].add(what)
            elif not isinstance(node, ast.Pass): rest.append((prefix, ast.dump(node)))
    walk(without_docstrings(ast.parse(source)).body, '')
    return dict(functions), rest, dict(imports)


def text_of(side, path):
    if path not in side.hashes: return ''
    with open(os.path.join(side.tree, path), encoding='utf-8') as f: return f.read()


def named_in(side, name):
    word = re.compile(rf'\b{re.escape(name)}\b')
    return any(word.search(text_of(side, path)) for path in side.hashes if path.endswith('.py'))


def called_unnamed(path, function):
    """Whether something may call `function` though no line of ours names it: in the stand-ins for NVDA and Windows (emu/, q2/, q3/) NVDA does, by names of its own."""
    return not path.startswith(RUNTIME) or DISPATCHED.fullmatch(function) is not None


def changes_in(path, base, other):
    if not path.endswith('.py'): return [Change(path, None, 'not Python')]
    try: (one, one_rest, one_imports), (two, two_rest, two_imports) = parts_of(text_of(base, path)), parts_of(text_of(other, path))
    except (SyntaxError, UnicodeDecodeError): return [Change(path, None, 'does not parse')]
    found = [] if one_rest == two_rest else [Change(path, None, 'outside a function')]
    if any(one_imports[name] != two_imports[name] for name in one_imports.keys() & two_imports.keys()): found.append(Change(path, None, 'an import gives a name another source'))      # a new or a gone name is told by the code that uses it
    for name in sorted({*one, *two}):
        if one.get(name) == two.get(name): continue
        if name not in one or name not in two:
            last, without = name.rsplit('.', 1)[-1], base if name not in one else other
            if not called_unnamed(path, last) and not named_in(without, last): continue      # only changed functions can call it, and those are judged themselves
        found.append(Change(path, name, None))
    return found


def changes(base, other):
    """The `Change`s between two sides (compare_replays.py `Side`)."""
    differing = sorted(path for path in {*base.hashes, *other.hashes} if base.hashes.get(path) != other.hashes.get(path))
    return [change for path in differing for change in changes_in(path, base, other)]


def told(change): return f'{change.path} {change.name}' if change.name else f'{change.path} ({change.what})'


def need_of(change):
    rows = NEEDS.get(change.path, {})
    return rows.get(change.name) or rows.get('*') or (rows.get('()') if change.name else None)


def needs_of(found, name_the_pages):
    """The alternatives a page must hold one of for any of `found` to matter; refused where one of them is not in `NEEDS`."""
    unknown = [told(change) for change in found if need_of(change) is None]
    if unknown: raise SystemExit(f"--changed cannot tell which pages these reach: {', '.join(unknown)}\n{name_the_pages}")
    return tuple(dict.fromkeys(alternative for change in found for alternative in need_of(change)))


def said(needs): return ', or '.join(' and '.join(HOLDS[thing] for thing in alternative) for alternative in needs)


# ---- what a page holds

ROW = re.compile(rb'\{"k": ?"(snap|page|ready)"')
PAGE = re.compile(rb'"page": ?(\d+)')
URL = re.compile(rb'"url": ?"((?:[^"\\]|\\.)*)"')
SCROLL_DEPTH = re.compile(rb'"pageY": ?([0-9.]+)')
IN_A_TREE = {'alert-node': re.compile(rb'"role": ?"alert"'), 'dialog-node': re.compile(rb'"role": ?"(?:dialog|alertDialog)"'), 'banner': re.compile(rb'"role": ?"banner"'),
             'click': re.compile(rb'"defaultActionVerb": ?"click"')}
EVENTS = {'alert': 'alert-event', 'live': 'live-event', 'native-dialog': 'dialog-event'}


def port_of(url):
    try: return urllib.parse.urlsplit(url).port if isinstance(url, str) else None
    except ValueError: return None


def held_by_a_tree(line):
    found = {name for name, pattern in IN_A_TREE.items() if pattern.search(line)}
    if any(float(depth) > 0 for depth in SCROLL_DEPTH.findall(line)): found.add('scrolled')
    return found


def held_by_an_event(body):
    found = {EVENTS[body['e']]} if body.get('e') in EVENTS else set()
    if body.get('dialogs') or body.get('frameDialogs') or (body.get('shared') or {}).get('open'): found.add('dialog-event')
    return found


def read_row(kind, line):
    """(the page's number, its address, what the row holds, the row's body as `whole_pages` reads it) of a `snap` or a `page` row. A tree is not parsed."""
    if kind == b'snap':
        page, url = PAGE.search(line), URL.search(line)
        number, address = page and int(page.group(1)), url and json.loads(b'"' + url.group(1) + b'"')
        return number, address, held_by_a_tree(line), {'page': number, 'url': address}
    body = json.loads(line)['body']
    return body.get('page'), body.get('url'), held_by_an_event(body), body


def runtime_replay():
    """The runtime's `replay.py`, imported where it is used: it sets up the runtime's own imports, which only a scan's process wants."""
    sys.path.append(os.path.join(HERE, '..', 'runtime'))
    import replay
    return replay


def replayed_ports(rows, drained):
    """The ports a replay of a recording reaches: None for all, else those of `replay.py`'s cut, for one with no drain (A11-970)."""
    if drained: return None
    found = runtime_replay().whole_pages(rows)
    return None if found is None else set(found[1]['ports'])


def held_in(lines):
    """{port: what its page holds} of the rows of a recording. A page's port is that of the first address with its number, and a browser reached again (`ready`) numbers its pages from the start (replay.py `whole_pages`)."""
    ports, holds, reached, rows, drained = {}, collections.defaultdict(set), 0, [], False
    drain = runtime_replay().DRAINED
    for line in lines:
        row = ROW.match(line)
        if row is None:
            drained = drained or line.startswith(drain)
            continue
        if row.group(1) == b'ready':
            reached += 1
            rows.append({'k': 'ready'})
            continue
        number, url, found, body = read_row(row.group(1), line)
        if number is None: continue
        rows.append({'k': row.group(1).decode(), 'body': body})
        which = reached, number
        holds[which] |= found
        if which not in ports and port_of(url): ports[which] = port_of(url)
    pages = collections.defaultdict(set)
    for which, port in ports.items(): pages[port] |= holds[which]
    reached_by_a_replay = replayed_ports(rows, drained)
    return pages if reached_by_a_replay is None else {port: found for port, found in pages.items() if port in reached_by_a_replay}


def units_of(records):
    """{port: units}: a page's speech records and the items of its sweeps' lists."""
    numbered = {record['page']: port_of(record.get('url')) for record in records if 'page' in record and port_of(record.get('url'))}
    units = collections.Counter()
    for record in records:
        port = port_of(record.get('url')) or numbered.get(record.get('page'))
        if record.get('kind') == 'speech': units[port] += 1
        elif record.get('kind') == 'sweep' and record.get('trigger') != 'asked': units[port] += sum(len(items) for items in (record.get('lists') or {}).values())
    return units


def scan(recording, records):
    """{port: {has, units}} of one recording and its worker's records."""
    with gzip.open(recording, 'rb') as f: pages = held_in(rp.before_the_cut(f))
    with open(records, encoding='utf-8') as f: units = units_of(json.load(f))
    return {str(port): {'has': sorted(holds), 'units': units[port]} for port, holds in pages.items()}


def scan_apart(recording):
    """`scan` in a process of its own, so that recordings are read side by side."""
    records = os.path.join(recording.batch, f'records-{recording.worker}.json')
    done = subprocess.run([sys.executable, os.path.abspath(__file__), recording.path, records], capture_output=True, text=True)
    if done.returncode: raise SystemExit(f'changed_pages: {recording.path} could not be read (exit {done.returncode})')
    return json.loads(done.stdout)


def kept_path(store, digest): return os.path.join(store, f'{digest}.{FORMAT}.pages')


def look_up(store, recordings):
    """({recording: its pages}, {recording: its hash}) of the recordings, the first only for those whose pages are kept."""
    kept, hashes = {}, {recording: file_hash(recording.path) for recording in recordings}
    for recording, digest in hashes.items():
        try:
            with open(kept_path(store, digest), encoding='utf-8') as f: kept[recording] = json.load(f)
        except (FileNotFoundError, ValueError): continue
        os.utime(kept_path(store, digest))      # used now: the last to be removed
    return kept, hashes


def read_missing(store, missing, hashes, width, hold=None):
    """{recording: its pages} of `missing`, read now and kept."""
    def read(recording):
        pages = scan_apart(recording)
        handle, temporary = tempfile.mkstemp(dir=store, suffix='.writing')
        with os.fdopen(handle, 'w', encoding='utf-8') as f: json.dump(pages, f)
        os.replace(temporary, kept_path(store, hashes[recording]))
        return pages
    found, _ = elastic_pool.run(missing, read, width, ask=elastic_pool.board(), hold=hold)
    return found


# ---- which pages

def newest_build(recordings):
    """(the newest build of a pass, its recordings)."""
    build = mg.newest_first({recording.build for recording in recordings})[0]
    return build, [recording for recording in recordings if recording.build == build]


def holds_one(page, needs): return any(set(alternative) <= set(page['has']) for alternative in needs)


def holders_of(found, pages, held, build):
    """{change: the ports of `held` it can reach}; refused where a change has none, since a run of the others would look like its proof."""
    holders = {}
    for change in found:
        need = need_of(change)
        holders[change] = sorted(int(port) for each in pages.values() for port, page in each.items() if int(port) in held and holds_one(page, need))
        if not holders[change]: raise SystemExit(f'--changed: no page of build {build} has {said(need)}: there is nothing to prove {told(change)} on')
    return holders


def choose(found, needs, build, pages, name_the_pages):
    """The `Choice` among `pages` ({recording: its pages}): those that hold what a change needs, the most units first, PAGES_AT_MOST of them in no more than RECORDINGS_AT_MOST recordings."""
    held = {int(port): (page['units'], recording) for recording, each in pages.items() for port, page in each.items()
            if int(port) in recording.ports and holds_one(page, needs)}
    holders = holders_of(found, pages, held, build)
    taken, recordings, over, fifth = [], [], [], []
    for port, (units, recording) in sorted(held.items(), key=lambda item: (-item[1][0], item[0])):
        if len(taken) == PAGES_AT_MOST: over.append(port)
        elif recording not in recordings and len(recordings) == RECORDINGS_AT_MOST: fifth.append(port)
        else:
            taken.append(port)
            if recording not in recordings: recordings.append(recording)
    for change, ports in holders.items():
        if set(ports).isdisjoint(taken): raise SystemExit(f"--changed: the pages with the most units leave none that {told(change)} reaches, of {', '.join(map(str, ports))}\n{name_the_pages}")
    lines = [f"--changed: {', '.join(map(told, found))}; {len(held)} pages of build {build} have {said(needs)}",
             f"{len(taken)} taken, most units first, in {len(recordings)} recordings: {', '.join(f'{port} ({held[port][0]})' for port in taken)}"]
    for limit, left in ((f'over the {PAGES_AT_MOST} pages', over), ('in a fifth recording', fifth)):
        if left: lines.append(f"left out, {limit}: {', '.join(map(str, left))}")
    return Choice([recording._replace(ports=tuple(port for port in recording.ports if port in taken)) for recording in recordings], [*lines, 'The next full pass proves the rest.'])


if __name__ == '__main__': print(json.dumps(scan(*sys.argv[1:])))
