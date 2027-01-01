"""A11-1093: the development pages that hold the construct a change touches, so that a fix reads all of those as guards and no others (results/dev-loop/README.md).

`next_batch.py guards <construct>` asks it of the last full pass on the host: of the newest build's recordings it parses, for each page, one tree (the last loaded one whose read had ended by the test's first key),
and it takes the boxes' words from the pass's units table. What a page's tree says is kept by the recording's hash and this code's, so that a second question is answered at once.

    python3 construct_pages.py <recording>      what each page of one recording says to every construct, as JSON: what `run` runs, one for each recording, side by side

Recordings and the units table hold third parties' words: what is printed is ports, counts and the names below (ADR 0047).
"""
import collections, functools, glob, json, os, re, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
for folder in (('..', 'runtime'), ('..', '..', 'emu')): sys.path.append(os.path.join(HERE, *folder))      # appended: a name there must not shadow one here
import changed_pages               # noqa: E402
import compare_replays             # noqa: E402
import elastic_pool                # noqa: E402
import only_pages                  # noqa: E402
import page_rows                   # noqa: E402
import reading_turn                # noqa: E402
import replay                      # noqa: E402
import replay_pass as rp           # noqa: E402
import standin                     # noqa: E402
from bundle_store import file_hash, private      # noqa: E402
from predictor.keys import MODIFIER_KEYS         # noqa: E402
from predictor.trees import is_invisible         # noqa: E402

Refused = only_pages.Refused
NVDA_ROLE_WORDS = {'link': 'link', 'button': 'button', 'toggleButton': 'toggle button', 'popUpButton': 'button', 'textField': 'edit', 'searchBox': 'edit', 'checkBox': 'check box', 'radioButton': 'radio button',
                   'comboBoxSelect': 'combo box', 'textFieldWithComboBox': 'combo box', 'tab': 'tab', 'menuItem': 'menu item', 'slider': 'slider'}      # how NVDA names the role of a control that has no name


# ---- the constructs. `of_tree(nodes)` is what a page's tree says, kept between runs; `decide(fact, stops)` is (True, False or None where it cannot be told, why not), `stops` being the boxes' words for the first Tab stop.

def image_in_link(nodes):
    """Whether a node with an image's role (standin.IMAGE_ROLES) and no name is below a link that has an address."""
    parent = {kid: node for node in nodes for kid in node.get('childrenIx', [])}
    for node in nodes:
        if node.get('role') not in standin.IMAGE_ROLES or node.get('name'): continue
        above = parent.get(node['ix'])
        while above is not None:
            if above.get('role') == 'link' and above.get('url'): return True
            above = parent.get(above['ix'])
    return False


def busy(nodes):
    """Whether an element other than a document is marked `aria-busy`."""
    return any(node.get('liveBusy') and node.get('role') != 'rootWebArea' for node in nodes)


def first_focusable(nodes):
    """{name, role} of the first node of the document that takes the focus and is not invisible, or None. The nodes are listed depth first. A document (the page's own, or a frame's) is no stop: a Tab goes on to what is in it."""
    for node in nodes:
        if node.get('role') != 'rootWebArea' and node.get('state', {}).get('focusable') and not is_invisible(node): return {'name': node.get('name') or '', 'role': node.get('role')}
    return None


def words_of(text): return f" {' '.join(re.findall(r'[^\W_]+', (text or '').casefold()))} "


def first_stop_is_another(fact, stops):
    """Whether what the boxes said at their first Tab names another control than the document's first focusable node: by its name, or by its role where it has none."""
    if not stops: return None, 'the pass has no first stop of the boxes for it'
    if fact is None: return None, 'its tree has no node that takes the focus'
    said = words_of(fact['name'])
    if not said.strip():
        if fact['role'] not in NVDA_ROLE_WORDS: return None, f"its first focusable node has no name and a role this cannot word ({fact['role']})"
        said = words_of(NVDA_ROLE_WORDS[fact['role']])
    return any(said not in words_of(text) for text in stops), None


Construct = collections.namedtuple('Construct', 'meaning of_tree decide')
CONSTRUCTS = {
    'image-in-link': Construct('an image with no name inside a link that has an address', image_in_link, lambda fact, stops: (fact, None)),
    'busy': Construct('an element marked aria-busy', busy, lambda fact, stops: (fact, None)),
    'first-stop-not-first-focusable': Construct("the boxes' first Tab stop is another control than the first focusable node of the document", first_focusable, first_stop_is_another),
}


# ---- one tree for each page of a recording

TIME, TOOK = re.compile(rb'"t":(\d+)'), re.compile(rb'"ms":([0-9.]+)')      # of a `snap` row: its own come before any of its nodes
LOADED = re.compile(rb'"docLoaded":(true|false)')      # the first is the root's
HELD_BACK = 4      # the newest loaded trees of a page kept until its first key is told: one being read as the key is pressed can come before it


def first_key_of(line):
    """(the page, the time) of a `page` row that tells a key the test pressed, or None."""
    if b'"e":"keydown"' not in line: return None
    body = json.loads(line)['body']
    if body.get('e') != 'keydown' or body.get('key') in MODIFIER_KEYS: return None
    return body.get('page'), body['t']


def trees_at_rest(lines):
    """{page number: the row of its last loaded tree whose read had ended by the test's first key} of the rows of a cut (page_rows.py). A page with no such tree is not in it."""
    held, keyed = collections.defaultdict(lambda: collections.deque(maxlen=HELD_BACK)), {}
    for line in lines:
        kind = page_rows.KIND.match(line).group(1)
        if kind == b'snap':
            page = int(page_rows.PAGE.search(line).group(1))
            loaded = LOADED.search(line)
            if page in keyed or (loaded and loaded.group(1) == b'false'): continue
            took = TOOK.search(line)
            held[page].append((int(TIME.search(line).group(1)) + float(took.group(1) if took else 0), line))
        elif kind == b'page':
            key = first_key_of(line)
            if key and key[0] not in keyed: keyed[key[0]] = key[1]
    found = {}
    for page, trees in held.items():
        ended = [line for end, line in trees if page not in keyed or end <= keyed[page]]
        if ended: found[page] = ended[-1]
    return found


def scan(recording):
    """{port: [{construct: fact} for each time the recording read the page]}."""
    found = collections.defaultdict(list)
    for cut in page_rows.cuts(replay.raw_lines(recording, True)):
        for line in trees_at_rest(cut.lines).values():
            body = json.loads(line)['body']
            port = changed_pages.port_of(body.get('url'))
            if port: found[str(port)].append({name: construct.of_tree(body['nodes']) for name, construct in CONSTRUCTS.items()})
    return dict(found)


# ---- the recordings of a pass, and what is kept of them

def kept_path(store, digest):
    read_with = (__file__, page_rows.__file__, replay.__file__, sys.modules[is_invisible.__module__].__file__, sys.modules['predictor.keys'].__file__)
    code = rp.sha(json.dumps([[file_hash(path) for path in read_with], standin.IMAGE_ROLES]).encode())[:16]
    return os.path.join(store, f'{digest}.{code}.holds')


def scan_apart(recording):
    """`scan` in a process of its own, so that recordings are read side by side."""
    done = subprocess.run([sys.executable, os.path.abspath(__file__), recording], capture_output=True, text=True)
    if done.returncode: raise Refused(f'{recording} could not be read (exit {done.returncode})')      # its stderr can quote a page (ADR 0047)
    return json.loads(done.stdout)


def read_kept(store, recording):
    """`scan` of the recording, as it was kept if it was read before."""
    path = kept_path(store, file_hash(recording))
    try:
        with open(path, encoding='utf-8') as f: pages = json.load(f)
        os.utime(path)      # used now: the last to be removed (compare_replays.py `tidy`)
        return pages
    except (FileNotFoundError, ValueError): pass
    pages = scan_apart(recording)
    handle, temporary = tempfile.mkstemp(dir=store, suffix='.writing')
    with os.fdopen(handle, 'w', encoding='utf-8') as f: json.dump(pages, f)
    os.replace(temporary, path)
    return pages


def pages_read(readings, build):
    """{port: [facts]} of every recording of `build`."""
    recordings = [path for batch in rp.batches_of(readings, build) for path in sorted(glob.glob(os.path.join(batch, 'recording-*.jsonl.gz')))]
    if not recordings: raise Refused(f'{readings} holds no recording of build {build}')
    store = private(os.path.expanduser(compare_replays.STORE))
    width = max(1, int(os.environ.get('ATOMAUT_BUDGET_JOBS') or 2))
    say = functools.partial(print, file=sys.stderr, flush=True)      # stdout is the answer: its first line is the ports
    found, _ = elastic_pool.run(recordings, lambda path: read_kept(store, path), width, ask=elastic_pool.board(), hold=reading_turn.alone_words, say=say)
    pages = collections.defaultdict(list)
    for path in recordings:
        for port, facts in found[path].items(): pages[int(port)] += facts
    return pages


def boxes_first_stops(out_dir, build):
    """{port: what the boxes said at the first Tab, each text once} of the units table of the pass."""
    path = os.path.join(out_dir, 'units', 'units.jsonl')
    if not os.path.exists(path): raise Refused(f'{path} does not exist: the pass has no units table')
    found = collections.defaultdict(set)
    with open(path, encoding='utf-8') as f:
        for line in f:
            unit = json.loads(line)
            if unit['build'] == build and unit['channel'] == 'stops' and unit['i'] == 0:
                found[unit['port']] |= {text for text in (unit.get('fleet_text_1'), unit.get('fleet_text_2')) if text}
    return {port: sorted(texts) for port, texts in found.items()}


# ---- the answer

def judged(name, facts, stops):
    """(True where any reading of the page holds the construct, False where one could be told and none does, None where none could; why not)."""
    answers = [CONSTRUCTS[name].decide(each[name], stops) for each in facts]
    if not answers: return None, 'the recordings hold no loaded tree of it'
    if any(holds for holds, _ in answers): return True, None
    if any(holds is False for holds, _ in answers): return False, None
    return None, answers[0][1]


def told(name, ports, not_judged, before, build):
    """The two lines of the answer: the ports, as `dev_loop.sh --only` takes them, and what they are of."""
    reasons = collections.defaultdict(list)
    for port, why in sorted(not_judged.items()): reasons[why].append(str(port))
    left = '; '.join(f"{why}: {', '.join(found)}" for why, found in sorted(reasons.items()))
    return [','.join(map(str, ports)),
            f"{len(ports)} pages hold {name} ({CONSTRUCTS[name].meaning}), of pass {before['pass'] or before['out']}, build {build}; not judged: {f'{len(not_judged)} ({left})' if not_judged else 'none'}"]


def run(name):
    """The lines that answer `guards <name>`."""
    if name not in CONSTRUCTS:
        known = ''.join(f'\n  {each}: {construct.meaning}' for each, construct in CONSTRUCTS.items())
        raise Refused(f'no construct is named {name!r}. The known ones (a new one is a row of CONSTRUCTS in construct_pages.py):{known}')
    before = only_pages.before_of(None)
    build = only_pages.builds_read(before['readings'])[0]
    stops = boxes_first_stops(before['out'], build)
    pages = pages_read(before['readings'], build)
    asked = sorted({only_pages.port_of(page['address']) for page in only_pages.primary_pages()['sample']} - {None})
    answers = {port: judged(name, pages.get(port, []), stops.get(port, [])) for port in asked}
    return told(name, [port for port, (holds, _) in answers.items() if holds], {port: why for port, (holds, why) in answers.items() if holds is None}, before, build)


if __name__ == '__main__': print(json.dumps(scan(sys.argv[1])))
