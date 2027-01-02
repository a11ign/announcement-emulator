"""A11-1006: two trees over the same recordings, by replay, with every answer remembered. It is what compares a base with a change: never write a script of your own for it.

    python3 compare_replays.py <base> [<other>] --recordings <pass>[:<port>,<port>...]... [--no-plans]
    python3 compare_replays.py <base> [<other>] --changed [--recordings <pass>]
    ... [--bundle <folder>]

<base> and <other> are each a commit or the folder of a checkout; <other> is this script's checkout when it is not given. <pass> is a folder of $DEV_LOOP_HOME/readings, or a path; with ports, the recordings that hold those pages
are replayed, each from its own rows alone (A11-1047, runtime/page_rows.py), and each answer is kept by page. A whole pass, asked for or by no --recordings at all (recordings/current), is refused unless --whole "<why>" says why (A11-1034). --changed picks the pages the changed code can answer differently on
(changed_pages.py).

Both sides replay with one bundle: the recorded pass's own wherever it holds what both trees name (their keep lists, and MathCAT's assets), else the newest installed one of the same NVDA and Python that does, and the run says so (A11-1241).
--bundle names it by hand: an unpacked bundle, of any NVDA. Exit status: 0 all the same, 1 some differ, 2 some failed or the command was refused.

Call it directly: it asks the board for its own lease, and only when there is something to replay. While a full pass or an exam is being read it waits for that to end (A11-1036). What the answers are kept by, and what is never kept, is in results/dev-loop/replay.md.
Recordings and answers hold third parties' words: only ports, counts, kinds, field names and hashes are printed.
"""
import argparse, collections, contextlib, difflib, fcntl, functools, glob, gzip, hashlib, json, os, re, shutil, subprocess, sys, tarfile, tempfile, time, urllib.parse, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.append(os.path.join(HERE, '..', 'runtime'))      # for page_rows alone: the replays load the runtime from their side's copy
import bundle_store                # noqa: E402
import changed_pages               # noqa: E402
import dev_loop as loop            # noqa: E402
import elastic_pool                # noqa: E402
import page_rows                   # noqa: E402
import reading_turn                # noqa: E402
import replay_pass as rp           # noqa: E402
from bundle_store import file_hash, hashes_under, private, tree_hash      # noqa: E402

KEEP_LIST = 'middleware/bundle/keep/linux-x64.txt'      # of a side: what it needs of a bundle. Not counted in the key, which has the bundle's own hash
COUNTED = ('middleware/runtime', 'emu', 'q2', 'q3')      # every folder of the repository a replay loads from, as the runtime bundle lays it out: all their files are in the key, but the tests
FORMAT = 2      # raised when what is stored, or what the key is made of, changes
REPLAY_ARGS = ('--report-focus',)
MEASURED = re.compile(rb'("(?:ms|speechMs)": )[0-9.]+|("sweepMs": )\[[^\]]*\]')      # the measured durations, which unchanged code does not give twice
UNSTEADY = b'"deadline"'      # a walk that the real clock ended (sweeper.SWEEP_GUARD): the answer depends on the host's load
STORE = os.path.join('~', '.local', 'share', 'a11ign', 'replay-answers')
STORE_LIMIT = 2 * 1024 ** 3
BUDGETED = 'COMPARE_REPLAYS_BUDGETED'
CALLER_PREFIXES = ('AE_', 'EMU_', 'ANNOUNCEMENT_EMULATOR_')
NAMED_UNITS = 20      # for each page

Side = collections.namedtuple('Side', 'tree hashes')
Recording = collections.namedtuple('Recording', 'build readings batch worker path ports')
Page = collections.namedtuple('Page', 'pages ports digest size')      # one cut of a recording (page_rows.py): the hash and the bytes of its rows
Answer = collections.namedtuple('Answer', 'packed replayed note')      # `packed` is None for a replay that failed, and `note` then says how
Planned = collections.namedtuple('Planned', 'recording keys plans bundle_hash bundle')      # one page: `recording.path` is its cut rows, `keys` is {side: key}, `plans` its step plans' file or None, `bundle` its entry in bundle_store.py
Job = collections.namedtuple('Job', 'side recording plans inputs bundle')      # one replay to be made


class Refused(Exception): pass


# ---- the two sides

def git(folder, *args):
    done = subprocess.run(['git', '-C', folder, *args], capture_output=True)
    if done.returncode: raise Refused(f'git {args[0]} failed in {folder}: {done.stderr.decode(errors="replace").strip()}')
    return done.stdout


def is_counted(path):
    name = os.path.basename(path)
    return not (name.startswith('test_') and name.endswith('.py')) and not name.endswith('.pyc') and '__pycache__' not in path.split('/')


def copy_checkout(folder, into):
    """The counted files of a checkout as they are now, the ones not committed or not yet added included."""
    top = git(folder, 'rev-parse', '--show-toplevel').decode().strip()
    for path in git(top, 'ls-files', '-z', '-co', '--exclude-standard', '--', *COUNTED).decode().split('\0'):
        source = os.path.join(top, path)
        if not path or not is_counted(path) or not os.path.lexists(source): continue      # listed and deleted
        target = os.path.join(into, path); os.makedirs(os.path.dirname(target), exist_ok=True)
        shutil.copyfile(source, target)


def copy_commit(commit, into, repo):
    found = git(repo, 'rev-parse', '--verify', '--quiet', f'{commit}^{{commit}}').decode().strip()
    present = [folder for folder in COUNTED if git(repo, 'ls-tree', found, '--', folder)]
    archive = into + '.tar'
    git(repo, 'archive', '--output', archive, found, '--', *present)
    with tarfile.open(archive) as tar: tar.extractall(into, members=[m for m in tar.getmembers() if m.isdir() or is_counted(m.name)], filter='data')
    os.remove(archive)


def export(spec, into):
    """The side `spec` (a checkout's folder or a commit) copied into `into`, and the hash of each file of the copy. The replay runs from the copy, so that what is not in the key is not there to be loaded."""
    os.makedirs(into)
    if os.path.isdir(spec): copy_checkout(spec, into)
    else: copy_commit(spec, into, REPO)
    if not os.path.exists(os.path.join(into, 'middleware', 'runtime', 'replay.py')): raise Refused(f'{spec} has no middleware/runtime/replay.py')
    return Side(into, hashes_under(into))


def key_of(side, bundle, rows, plans, args=REPLAY_ARGS):
    """What a page's answer is remembered by: everything that can change it. `rows` is the hash of the page's cut rows, so a recording that gains or loses another page keeps this one's answer."""
    return rp.sha(json.dumps({'format': FORMAT, 'tree': tree_hash(side.hashes), 'bundle': bundle, 'rows': rows, 'args': list(args), 'plans': plans}, sort_keys=True).encode())


# ---- the bundle of both sides (A11-1241)

def keep_list_of(spec, repo):
    """The text of the keep list of the side `spec` (a checkout's folder or a commit of `repo`), or None where it has none."""
    if os.path.isdir(spec):
        path = os.path.join(git(spec, 'rev-parse', '--show-toplevel').decode().strip(), KEEP_LIST)
        if not os.path.exists(path): return None
        with open(path, encoding='utf-8') as f: return f.read()
    if not git(repo, 'ls-tree', spec, '--', KEEP_LIST): return None
    return git(repo, 'show', f'{spec}:{KEEP_LIST}').decode()


def needed_by_both(specs, sides):
    """The paths of a bundle that either side needs: {name: spec} and {name: Side}."""
    return set().union(*(bundle_store.needed_by(keep_list_of(spec, REPO), 'emu/mathcat_standin.py' in sides[name].hashes) for name, spec in specs.items()))


def lacking_words(missing): return f'lacks {len(missing)} files that these trees need, such as {", ".join(missing[:3])}'


def nvda_and_python(identity): return 'an NVDA and a Python it does not say' if identity is None else f'NVDA {identity[0][:8]} and Python {identity[1]}'


def bundle_by_hand(bundles, home, build, needed, folder):
    """What `bundle_for` answers where --bundle names `folder`."""
    folder = os.path.abspath(folder)
    if not os.path.exists(os.path.join(folder, 'python', 'bin', 'python3')): raise Refused(f'--bundle {folder} is no unpacked bundle: it has no python/bin/python3')
    missing = bundle_store.lacks(folder, needed)
    if missing: raise Refused(f'--bundle {folder} {lacking_words(missing)}')
    lines = []
    try: recorded = bundle_store.identity(rp.bundle_of(home, build))
    except SystemExit: pass      # the recorded pass's bundle is gone: there is nothing to tell it apart from
    else:
        given = bundle_store.identity(folder)
        if given != recorded: lines.append(f'--bundle is of {nvda_and_python(given)}, and the recorded bundle of {build} in {home} is of {nvda_and_python(recorded)}')
    return bundles.take(folder, build, lambda *_: folder), lines


def taken_if_it_holds(bundles, folder, build, identity, needed):
    """The installed bundle `folder` taken into the store, (the folder there, the hash); None where it is of another NVDA or Python or lacks a needed file, or went or changed as it was taken."""
    def holds(bundle): return bundle_store.identity(bundle) == identity and not bundle_store.lacks(bundle, needed)
    if not holds(folder): return None
    try: taken = bundles.take(bundle_store.home_of(folder), build, lambda *_: folder)
    except (SystemExit, OSError): return None      # a reading deletes and installs the bundle of its home as it starts
    return taken if holds(taken[0]) else None      # the copy, which may be of a build made since the look


def bundle_for(bundles, home, build, needed, by_hand=None):
    """((the folder, the hash) of the bundle both sides replay the recordings of `build` in `home` with, the lines that say why it is not the recorded one)."""
    if by_hand: return bundle_by_hand(bundles, home, build, needed, by_hand)
    entry, digest = bundles.take(home, build, rp.bundle_of)
    missing = bundle_store.lacks(entry, needed)
    if not missing: return (entry, digest), []
    said = f'the recorded bundle of {build} in {home} {lacking_words(missing)}'
    recorded = bundle_store.identity(entry)
    for folder in bundle_store.installed(build) if recorded else []:
        taken = taken_if_it_holds(bundles, folder, build, recorded, needed)
        if taken: return taken, [f'{said}: both sides replay with the one of {bundle_store.home_of(folder)}']
    raise Refused(f'{said}, and no installed bundle of {nvda_and_python(recorded)} holds them all.\n'
                  'Build one with middleware/bundle/build.sh linux-x64 <folder>, unpack the archive and give --bundle <the unpacked folder>.')


# ---- the pages of a recording

def cuts_path(store, digest): return os.path.join(store, f'{digest}.{FORMAT}-{file_hash(page_rows.__file__)[:16]}.cuts')      # another way of cutting gives other rows


def recall_cuts(store, digest):
    """The `Page`s of the recording of hash `digest`, as they were kept when it was last cut, or None."""
    try:
        with open(cuts_path(store, digest), encoding='utf-8') as f: kept = [Page(tuple(pages), tuple(ports), rows, size) for pages, ports, rows, size in json.load(f)]
        os.utime(cuts_path(store, digest))      # used now: the last to be removed
    except (FileNotFoundError, ValueError, TypeError): return None
    return kept


@contextlib.contextmanager
def written_at_once(path):
    """A file to write, which is at `path` with all that was written to it, or not at all."""
    handle, temporary = tempfile.mkstemp(dir=os.path.dirname(path), suffix='.writing')
    with os.fdopen(handle, 'wb') as f: yield f
    os.replace(temporary, path)


def page_of(cut):
    """The `Page` of a cut. Its rows are read one at a time: a page's are over 100 MB, and no copy of them all is made."""
    digest, size = hashlib.sha256(), 0
    for line in cut.lines:
        digest.update(line); digest.update(b'\n')
        size += len(line) + 1
    return Page(cut.pages, cut.ports, digest.hexdigest(), size)


def cut_path(folder, digest): return os.path.join(folder, f'{digest}.jsonl.gz')


def cut_recording(store, recording, digest, into, wanted):
    """The `Page`s of a recording, which are kept, and in `into` the rows of each that `wanted` says yes to."""
    found = []
    for cut in page_rows.cuts(changed_pages.runtime_replay().raw_lines(recording.path, True)):
        page = page_of(cut)
        found.append(page)
        if not wanted(page): continue
        with written_at_once(cut_path(into, page.digest)) as f, gzip.GzipFile(fileobj=f, mode='wb', compresslevel=1) as packed:
            for line in cut.lines: packed.write(line); packed.write(b'\n')
    with written_at_once(cuts_path(store, digest)) as f: f.write(json.dumps(found).encode())
    return found


def cut_recordings(store, recordings, digests, into, wanted):
    """{recording: its `Page`s} of `recordings`, read side by side."""
    os.makedirs(into, exist_ok=True)
    found, _ = elastic_pool.run(list(recordings), lambda r: cut_recording(store, r, digests[r], into, lambda page: wanted(r, page)), lease_width(), ask=elastic_pool.board(), hold=reading_turn.alone_words)
    return found


# ---- the answers that are kept

def answer_path(store, key): return os.path.join(store, f'{key}.answer')


def recall(store, key):
    """The packed answer of `key`, or None: none is kept, or the file is not what was written."""
    path = answer_path(store, key)
    try:
        with open(path, 'rb') as f: digest, _, packed = f.read().partition(b'\n')
        if digest.decode('ascii', 'replace') != rp.sha(packed): return None
        os.utime(path)      # used now: the last to be removed
    except FileNotFoundError: return None
    return packed


def remember(store, key, packed):
    with written_at_once(answer_path(store, key)) as f: f.write(rp.sha(packed).encode() + b'\n' + packed)


@contextlib.contextmanager
def locked(store, key):
    """Held while `key` is replayed, so that two runs that need one answer make it once."""
    with open(os.path.join(private(os.path.join(store, 'locks')), key), 'w') as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield


def tidy(store, used, limit=STORE_LIMIT):
    """Removes the least recently used files of the store until it holds no more than `limit` bytes, but none of the keys this run used."""
    kept = []
    for entry in os.scandir(store):
        with contextlib.suppress(FileNotFoundError):      # another run renamed or removed it since the listing
            if entry.is_file(): kept.append((entry.stat().st_mtime, entry.stat().st_size, entry.name, entry.path))
    held = sum(size for _, size, _, _ in kept)
    for _, size, name, path in sorted(kept):
        if held <= limit: break
        if name.split('.')[0] in used: continue
        held -= size
        with contextlib.suppress(FileNotFoundError): os.remove(path)


# ---- one replay

def environment(recording, plans, bundle, environ=None):
    """The environment of a replay: nothing of the caller's that the runtime or the emulator reads, and what replay_pass.py sets."""
    clean = {name: value for name, value in (os.environ if environ is None else environ).items() if not name.startswith(CALLER_PREFIXES)}
    env = rp.replay_env(bundle, recording.readings, environ=clean, plans=plans)
    if plans is None: env.pop('AE_SWEEP_PLANS', None)      # replay_env takes the recorded ones where it is given none
    return env


def exception_of(stderr):
    """The type of the exception a traceback ends with, and nothing of its message."""
    last = (stderr.strip().splitlines() or [''])[-1]
    found = re.match(r'(?:[\w]+\.)*(\w*(?:Error|Exception|Exit|Interrupt))\b', last)
    return found.group(1) if found else 'no exception named'


def replay(side, recording, plans, bundle, out):
    """(the answer's bytes, None), or (None, what the replay said)."""
    command = [os.path.join(bundle, 'python', 'bin', 'python3'), '-I', os.path.join(side.tree, 'middleware', 'runtime', 'replay.py'), recording.path, *REPLAY_ARGS, '--out', out]
    done = subprocess.run(command, capture_output=True, text=True, errors='replace', env=environment(recording, plans, bundle))
    if done.returncode: return None, f'exit {done.returncode}, {exception_of(done.stderr)}\n{done.stderr}'
    with open(out, 'rb') as f: data = f.read()
    os.remove(out)
    data = data.replace(side.tree.encode(), b'<tree>')      # the copy is in another folder every run
    return MEASURED.sub(lambda m: (m.group(1) or m.group(2)) + b'0', data), None


def unsteady(data):
    """Why another replay of the same inputs may not say the same, so that this answer is not remembered; None where nothing says so."""
    if UNSTEADY in data: return 'a walk was ended by the real clock'
    told = json.loads(data)
    lost = told['stats'].get('failedSweeps') or any(r.get('where') == 'sweeper' or (r.get('planned') or {}).get('error') for r in told['records'])
    return 'a sweep failed' if lost else None


def inputs_of(recording, bundle):
    """(the bundle's hash, the recording's): what a replay reads and could be changed under it."""
    return tree_hash(hashes_under(bundle)), file_hash(recording.path)


def answer(store, key, job):
    with locked(store, key):
        packed = recall(store, key)      # another run may have made it while this one waited
        if packed is not None: return Answer(packed, False, None)
        data, said = replay(job.side, job.recording, job.plans, job.bundle, os.path.join(job.side.tree, f'{key}.json'))
        if data is None:
            error = os.path.join(store, f'{key}.error.txt')
            with open(error, 'w', encoding='utf-8') as f: f.write(said)
            return Answer(None, True, f'{said.splitlines()[0]}; in full: {error}')
        if inputs_of(job.recording, job.bundle) != job.inputs: return Answer(None, True, 'the bundle or the recording changed while it was replayed')
        packed = zlib.compress(data, 1)
        why = unsteady(data)
        if why: return Answer(packed, True, f'not remembered: {why}')
        remember(store, key, packed)
        return Answer(packed, True, None)


# ---- what differs

def port_of(record):
    url = record.get('url')
    try: return urllib.parse.urlsplit(url).port if isinstance(url, str) else None
    except ValueError: return None


def by_page(records, ports):
    """{page: {group: [record]}}: a page is `port <n>`, and a group is a record's kind with its cause."""
    pages = collections.defaultdict(lambda: collections.defaultdict(list))
    for record in records:
        port = port_of(record) or ports.get(record.get('page'))
        page = f'port {port}' if port else f"page {record['page']}" if 'page' in record else 'no page'
        cause = record.get('cause') or record.get('what')
        pages[page][f"{record.get('kind')} {cause}" if cause else str(record.get('kind'))].append(record)
    return pages


def numbers_that_differ(base, other):
    """The numbers (from 1) of the items of two lists that differ: one inserted item is one, and not every item after it."""
    a, b = ([json.dumps(item, sort_keys=True) for item in items] for items in (base, other))
    found = []
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(a=a, b=b, autojunk=False).get_opcodes():
        if tag == 'insert': found += range(j1 + 1, j2 + 1)
        elif tag != 'equal': found += range(i1 + 1, i1 + 1 + max(i2 - i1, j2 - j1))
    return found


def differing_fields(a, b): return sorted(name for name in {*a, *b} if a.get(name) != b.get(name))


def sweep_units(a, b):
    units, fields = [], []
    for prefix, one, two in (('', a, b), ('planned ', a.get('planned') or {}, b.get('planned') or {})):
        lists, others = one.get('lists') or {}, two.get('lists') or {}
        for name in differing_fields(lists, others): units += [f'{prefix}{name} {n}' for n in numbers_that_differ(lists.get(name, []), others.get(name, []))]
        fields += [prefix + name for name in differing_fields(one, two) if name not in ('lists', 'planned')]
    return units, fields


def page_units(base, other):
    """What differs between the two {group: [record]} of one page: the units, then the fields that are in none."""
    units, fields = [], []
    for group in sorted({*base, *other}):
        a, b = base.get(group, []), other.get(group, [])
        if group != 'sweep':
            units += [f'{group} {n}' for n in numbers_that_differ(a, b)]
            continue
        for n in range(max(len(a), len(b))):
            which = f'sweep {n + 1} ' if max(len(a), len(b)) > 1 else ''
            if n >= len(a) or n >= len(b): units.append(f'sweep {n + 1} (on one side only)'); continue
            found, others = sweep_units(a[n], b[n])
            units += [which + unit for unit in found]; fields += [f'{which}sweep field {name}' for name in others]
    return units + fields


def differences(base, other):
    """The lines that name what differs between two answers: each page's units, then the fields of the output beside its records."""
    a, b = json.loads(base), json.loads(other)
    ports = {record['page']: port_of(record) for output in (a, b) for record in output['records'] if 'page' in record and port_of(record)}
    one, two = by_page(a['records'], ports), by_page(b['records'], ports)
    lines = []
    for page in sorted({*one, *two}):
        units = page_units(one.get(page, {}), two.get(page, {}))
        if units: lines.append(f"  {page}: {', '.join(units[:NAMED_UNITS])}" + (f', and {len(units) - NAMED_UNITS} more' if len(units) > NAMED_UNITS else ''))
    for name in differing_fields(a, b):
        if name == 'records': continue
        inner = differing_fields(a[name], b[name]) if isinstance(a.get(name), dict) and isinstance(b.get(name), dict) else []
        lines += [f'  {name}.{field}' for field in inner] or [f'  {name}']
    return lines or ['  records: the same on each page, in another order']


# ---- the run

def named(spec):
    """(the pass's folder, the ports named) of one `--recordings`: <pass>[:<port>,<port>...]."""
    name, ports = spec, set()
    with_ports = re.fullmatch(r'(.*):(\d+(?:,\d+)*)', spec)
    if with_ports: name, ports = with_ports.group(1), {int(port) for port in with_ports.group(2).split(',')}
    kept = os.path.join(loop.loop_home(), 'readings', name)
    return os.path.realpath(kept if os.sep not in name and os.path.isdir(kept) else name), ports


def recordings_named_by(spec):
    """The recordings of one `--recordings`."""
    readings, ports = named(spec)
    index = rp.read_index(readings)
    batches = rp.chosen_recordings(readings, index, ports) if ports else {build: {batch: rp.pair(batch) for batch in rp.batches_of(readings, build)} for build in index['builds']}
    found = []
    for build, each in batches.items():
        for batch, workers in each.items():
            pages = rp.pages_of_workers(batch, index.get('bind'))
            found += [Recording(build, readings, batch, worker, path, tuple(sorted(pages.get(worker, ())))) for worker, path in workers.items()]
    return found


def current_pass(): return os.path.join(loop.loop_home(), 'recordings', 'current')


def recordings_of(specs):
    """The recordings to read, each once, the longest first. `ports` is those asked of it, or all of its worker's where its pass is named with no port."""
    found, asked = {}, passes_asked_for(specs)
    for spec in specs or [current_pass()]:
        for recording in recordings_named_by(spec):
            ports = asked[recording.readings]
            found.setdefault(os.path.realpath(recording.path), recording if ports is None else recording._replace(ports=tuple(sorted(ports & set(recording.ports)))))
    if not found: raise Refused('there is no recording to replay')
    longest = rp.longest_first([(r.build, r.batch, r.worker, r.path) for r in found.values()])
    return [found[os.path.realpath(task[3])] for task in longest]


# ---- how much is asked for (A11-1034)

def size_of_pass(readings):
    """(the ports of every page of a pass, how many recordings it has). No recording is read: one that belongs to no worker stops only a run that replays its batch."""
    index = rp.read_index(readings)
    batches = [batch for build in index['builds'] for batch in rp.batches_of(readings, build)]
    ports = {port for batch in batches for each in rp.pages_of_workers(batch, index.get('bind')).values() for port in each}
    return ports, sum(len(glob.glob(os.path.join(batch, 'recording-*.jsonl.gz'))) for batch in batches)


def name_the_pages(readings):
    kept = os.path.realpath(os.path.join(loop.loop_home(), 'readings'))
    name = os.path.basename(readings) if os.path.dirname(readings) == kept else readings      # as `--recordings` finds it again
    return f"Name the pages: --recordings {name}:<port>,<port>  (the ticket's pages, and those where the change fires)"


def passes_asked_for(specs):
    """{pass folder: the ports named of it, None where one spec names the pass and no port}."""
    asked = {}
    for spec in specs or [current_pass()]:
        readings, ports = named(spec)
        before = asked.get(readings, set())
        asked[readings] = before | ports if ports and before is not None else None
    return asked


def refuse_a_whole_pass(specs):
    """Refuses no `--recordings`, and a pass whose every page is asked for, unless it is a reading of a few pages (only.txt, A11-876). Before a tree is copied, a file hashed or a lease asked for."""
    for readings, ports in passes_asked_for(specs).items():
        if specs and os.path.exists(os.path.join(readings, rp.ONLY)): continue
        pages, recordings = size_of_pass(readings)
        if ports is not None and not pages <= ports: continue
        raise Refused(f'this is a whole pass ({len(pages)} pages, {recordings} recordings), which takes over an hour and holds the host for every other ticket.\n'
                      f'{name_the_pages(readings)}\nor let the tool pick them: --changed\nThe next full pass proves the rest. If all of it is needed: --whole "<why>"')


def how_much(specs, recordings):
    """What a run of named pages says before it starts, and nothing for one that names none."""
    asked = passes_asked_for(specs)
    pages = sum(len(ports) for ports in asked.values() if ports)
    if not pages: return []
    every = sum(size_of_pass(readings)[1] for readings in asked)
    return [f'{pages} pages asked for, in {len(recordings)} of the {every} recordings, each replayed from its own rows']


def refuse_options(a):
    if a.whole is not None and not a.whole.strip(): raise Refused('--whole needs the reason: --whole "<why>"')
    if not a.changed: return
    if a.whole is not None: raise Refused('--changed picks a few pages and --whole asks for all of them: give one')
    if len(a.recordings or []) > 1 or any(named(spec)[1] for spec in a.recordings or []): raise Refused('--changed picks the pages itself, from one pass: give --recordings <pass>, with no ports')


def changed_choice(spec, found, store):
    """(the `Choice` of `--changed` for the changes `found`, the hashes of the recordings read), or None where there is a recording to read and no lease yet."""
    readings = named(spec)[0]
    name = name_the_pages(readings)
    needs = changed_pages.needs_of(found, name)
    build, recordings = changed_pages.newest_build(recordings_named_by(readings))
    pages, hashes = changed_pages.look_up(store, recordings)
    missing = [recording for recording in recordings if recording not in pages]
    if missing:
        if lease_to_ask(os.environ): return None
        pages.update(changed_pages.read_missing(store, missing, hashes, lease_width(), hold=reading_turn.alone_words))
    return changed_pages.choose(found, needs, build, {recording: pages[recording] for recording in recordings}, name), set(hashes.values())


def has_its_own_clock(path):
    """Whether the recording kept the runtime's own inputs (its first row is `meta`). An older one is replayed by the real clock, and not twice the same."""
    with gzip.open(path, 'rt', encoding='utf-8') as f: first = next(rp.before_the_cut(f), None)
    return first is not None and json.loads(first).get('k') == 'meta'


def wanted_of(asked, recording, page):
    """Whether `page` of `recording` is to be replayed: any port it names is asked for, or the run names none."""
    ports = asked.get(recording)
    return ports is None or not ports.isdisjoint(page.ports)


def missing_pages(recordings, asked, cuts):
    """The lines that say which recording holds no whole page of a port its worker walked (a runtime that was killed, A11-970). Refuses a port that was named and that no recording of its pass holds."""
    held = collections.defaultdict(set)
    for recording in recordings: held[recording.readings].update(*(page.ports for page in cuts[recording]))
    lines = []
    for recording in recordings:
        named_nowhere = sorted((asked[recording] or set()) - held[recording.readings])
        if named_nowhere: raise Refused(f"the recordings of {recording.readings} hold no whole page on port {', '.join(map(str, named_nowhere))}")
        gone = sorted(set(recording.ports) - {port for page in cuts[recording] for port in page.ports})
        if gone: lines.append(f"left out, no whole page in the recording: {name_of(recording._replace(ports=tuple(gone)))}")
    return lines


def plans_of(source, ports, into):
    """(a file with the step plans of the pages on `ports`, its hash), from the plans file `source`; (None, None) where it has none of them. What was hashed is what is replayed."""
    if not os.path.exists(source): return None, None
    with open(source, encoding='utf-8') as f: every = json.load(f)
    held = {address: plan for address, plan in every.items() if port_of({'url': address}) in ports}
    if not held: return None, None
    data = json.dumps(held, sort_keys=True).encode()
    path = os.path.join(into, f'plans-{rp.sha(data)}.json')
    with open(path, 'wb') as f: f.write(data)
    return path, rp.sha(data)


def pages_of(store, recordings, asked, digests, into):
    """{recording: its `Page`s}, as they are kept, or read now with the rows of those asked for; None where there is one to read and no lease yet."""
    cuts = {recording: kept for recording in recordings if (kept := recall_cuts(store, digests[recording])) is not None}
    unread = [recording for recording in recordings if recording not in cuts]
    if unread:
        if lease_to_ask(os.environ): return None
        cuts.update(cut_recordings(store, unread, digests, into, lambda recording, page: wanted_of(asked, recording, page)))
    return cuts


def write_missing_cuts(store, planned, digests, into):
    """Writes the rows of each page of `planned` [(recording, `Planned`)] that an answer is missing for and that has none; False where there is one to write and no lease yet."""
    missing = [(recording, each) for recording, each in planned if any(recall(store, key) is None for key in each.keys.values())]
    unwritten = list(dict.fromkeys(recording for recording, each in missing if not os.path.exists(each.recording.path)))
    if not unwritten: return True
    if lease_to_ask(os.environ): return False
    paths = {each.recording.path for _, each in missing}
    cut_recordings(store, unwritten, digests, into, lambda recording, page: cut_path(into, page.digest) in paths)
    if not all(map(os.path.exists, paths)): raise Refused('a recording changed while it was read')
    return True


def plan_the_run(recordings, every_page, sides, use_plans, work, store, bundle_of_build):
    """(a `Planned` for each page asked for of `recordings` (each with the ports asked of it), the longest first; the lines of what is left out, and of a bundle that is not the recorded one), or None where there is a recording to read and no lease yet. Every page of a pass in `every_page` is
    asked for. `bundle_of_build(home, build)` is `bundle_for`'s, asked once for each. A `Planned`'s `recording` is the page's: `path` is its cut rows, which are written only where an answer is missing."""
    digests = {recording: file_hash(recording.path) for recording in recordings}
    asked = {recording: None if recording.readings in every_page else set(recording.ports) for recording in recordings}
    into = os.path.join(work, 'cuts')
    cuts = pages_of(store, recordings, asked, digests, into)
    if cuts is None: return None
    left_out = missing_pages(recordings, asked, cuts)
    planned = []      # (the bytes of the page's rows, its recording, its `Planned`)
    chosen = {}
    for recording in recordings:
        of = os.path.dirname(os.path.dirname(recording.readings)), recording.build
        if of not in chosen:
            chosen[of] = bundle_of_build(*of)
            left_out = [*chosen[of][1], *left_out]
        bundle, bundle_hash = chosen[of][0]
        for page in cuts[recording]:
            if not wanted_of(asked, recording, page): continue
            plans, plans_hash = plans_of(os.path.join(recording.readings, rp.SWEEP_PLANS), set(page.ports), work) if use_plans else (None, None)
            keys = {name: key_of(side, bundle_hash, page.digest, plans_hash) for name, side in sides.items()}
            planned.append((page.size, recording, Planned(recording._replace(path=cut_path(into, page.digest), ports=page.ports), keys, plans, bundle_hash, bundle)))
    if not planned: raise Refused('\n'.join(['there is no whole page to replay', *left_out]))
    if not write_missing_cuts(store, [(recording, each) for _, recording, each in planned], digests, into): return None
    return [each for _, _, each in sorted(planned, key=lambda item: -item[0])], left_out


def name_of(recording):
    return f"{recording.build} {os.path.basename(os.path.realpath(recording.readings))} {os.path.basename(os.path.normpath(recording.batch))} ports {','.join(map(str, recording.ports)) or 'none'}"


def report(planned, answers, seconds, say=print):
    counts = collections.Counter(); pages = 0
    for each in planned:
        recording = each.recording
        base, other = answers[each.keys['base']], answers[each.keys['other']]
        pages += len(recording.ports)
        how = ', '.join(f"{name} {'replayed' if a.replayed else 'remembered'}" for name, a in (('base', base), ('other', other)))
        notes = ''.join(f'; {name}: {a.note}' for name, a in (('base', base), ('other', other)) if a.note)
        if base.packed is None or other.packed is None:
            counts['failed'] += 1; say(f'{name_of(recording)}: FAILED ({how}){notes}'); continue
        one, two = zlib.decompress(base.packed), zlib.decompress(other.packed)
        counts['same' if one == two else 'different'] += 1
        say(f"{name_of(recording)}: {'same' if one == two else 'DIFFERS'} ({how}){notes}")
        if one != two: say('\n'.join(differences(one, two)))
    replayed = sum(a.replayed for a in answers.values())
    say(f"replays: {counts['same']} same, {counts['different']} different, {counts['failed']} failed; pages: {pages}; answers: {len(answers) - replayed} remembered, {replayed} replayed; {seconds:.0f} seconds")
    return 2 if counts['failed'] else 1 if counts['different'] else 0


def lease_to_ask(environ):
    """The atomaut to start again under, or None: a lease is held, was asked for, or there is no board (CI)."""
    if environ.get(BUDGETED) or environ.get('ATOMAUT_BUDGET_JOBS'): return None
    return shutil.which('atomaut', path=environ.get('PATH'))


def look_up(store, planned, sides):
    """({key: Answer} of what is remembered, {key: Job} of what is not), the latter in the order the jobs start: the longest recording first, its two sides side by side."""
    answers, missing = {}, {}
    for each in planned:
        for name, key in each.keys.items():
            if key in answers or key in missing: continue
            packed = recall(store, key)
            if packed is None: missing[key] = Job(sides[name], each.recording, each.plans, (each.bundle_hash, file_hash(each.recording.path)), each.bundle)
            else: answers[key] = Answer(packed, False, None)
    return answers, missing


def lease_width(): return max(1, int(os.environ.get('ATOMAUT_BUDGET_JOBS') or os.cpu_count() or 2))


def replay_missing(store, missing):
    done, _ = elastic_pool.run(list(missing), lambda key: answer(store, key, missing[key]), lease_width(), ask=elastic_pool.board(), hold=reading_turn.alone_words)
    return done


def stay_in_use(specs):
    """Holds each pass's folder open until this process ends. A full pass tidies older passes as it ends (tidy_passes.py), and a run that waits or is held for it (A11-1036) has no replay under way that names one."""
    for spec in specs or [current_pass()]:
        with contextlib.suppress(OSError): os.open(named(spec)[0], os.O_RDONLY)      # one that is not there is refused where it is read


def compare(a, work, store, started):
    """The exit status, or None where there is something to replay and no lease yet."""
    refuse_options(a)
    stay_in_use(a.recordings)
    if a.whole is None and not a.changed: refuse_a_whole_pass(a.recordings)
    specs = {'base': a.base, 'other': a.other or REPO}
    sides = {name: export(spec, os.path.join(work, name)) for name, spec in specs.items()}
    used, whole = set(), [] if a.whole is None else [f'whole pass: {a.whole.strip()}']
    if a.changed:
        found = changed_pages.changes(sides['base'], sides['other'])
        if not found:
            print('--changed: nothing that runs differs (comments, docstrings and import lines that give no name another source are not counted): nothing to replay')
            return 0
        chosen = changed_choice(a.recordings[0] if a.recordings else current_pass(), found, store)
        if chosen is None: return None
        choice, used = chosen
        recordings, said_first = choice.recordings, choice.lines
    else:
        recordings = recordings_of(a.recordings)
        said_first = whole + how_much(a.recordings, recordings)
    old = [name_of(r) for r in recordings if not has_its_own_clock(r.path)]
    if old: raise Refused('recorded without the runtime\'s own clock, so a replay is not twice the same: ' + '; '.join(old))
    with bundle_store.held() as bundles:      # until the last replay has ended
        every_page = set() if a.changed else {readings for readings, ports in passes_asked_for(a.recordings).items() if ports is None}
        bundle_of_build = functools.partial(bundle_for, bundles, needed=needed_by_both(specs, sides), by_hand=a.bundle)
        planned = plan_the_run(recordings, every_page, sides, not a.no_plans, work, store, bundle_of_build)
        if planned is None: return None
        planned, left_out = planned
        answers, missing = look_up(store, planned, sides)
        if missing and lease_to_ask(os.environ): return None
        for line in [*said_first, *left_out]: print(line, flush=True)
        if missing:
            print(f'== {len(missing)} answers to replay, {len(answers)} remembered', flush=True)
            answers.update(replay_missing(store, missing))
    status = report(planned, answers, time.monotonic() - started)
    for line in whole: print(line)
    tidy(store, set(answers) | used | {file_hash(recording.path) for recording in recordings})
    return status


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('base'); ap.add_argument('other', nargs='?'); ap.add_argument('--recordings', action='append'); ap.add_argument('--no-plans', action='store_true')
    ap.add_argument('--changed', action='store_true'); ap.add_argument('--whole', metavar='<why>'); ap.add_argument('--bundle', metavar='<folder>')
    a = ap.parse_args(argv)
    started = time.monotonic()
    try:
        store = private(os.path.expanduser(STORE))
        with tempfile.TemporaryDirectory(prefix='compare-replays-') as work: status = compare(a, os.path.realpath(work), store, started)
    except (Refused, OSError, ValueError, SystemExit) as e:      # replay_pass.py refuses with SystemExit
        print(f'compare_replays: {e}', file=sys.stderr)
        return 2
    except Exception as e:      # a crash must not end as "some differ"; its message may hold a page's words
        print(f'compare_replays: failed with {type(e).__name__}', file=sys.stderr)
        return 2
    if status is None:      # outside the folder above, which an exec would leave behind
        atomaut = lease_to_ask(os.environ)
        pinned = [] if a.recordings else ['--recordings', os.path.realpath(current_pass())]      # a pass that is waited for moves `current`
        reading_turn.wait_while_alone('compare_replays')      # before the lease, which would hold cores the reading needs
        sys.stdout.flush()
        os.execve(atomaut, [atomaut, 'budget', 'run', '--elastic', '--name=compare-replays', '--', sys.executable, os.path.abspath(__file__), *argv, *pinned], {**os.environ, BUDGETED: '1'})
    return status


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
