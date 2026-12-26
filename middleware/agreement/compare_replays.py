"""A11-1006: two trees over the same recordings, by replay, with every answer remembered. It is what compares a base with a change: never write a script of your own for it.

    python3 compare_replays.py <base> [<other>] [--recordings <pass>[:<port>,<port>...]]... [--no-plans]

<base> and <other> are each a commit or the folder of a checkout; <other> is this script's checkout when it is not given. <pass> is a folder of $DEV_LOOP_HOME/readings, or a path; with ports, the recordings that hold those pages
are replayed, each one whole. With no --recordings it is all of recordings/current. Exit status: 0 all the same, 1 some differ, 2 some failed or the command was refused.

Call it directly: it asks the board for its own lease, and only when there is something to replay. What the answers are kept by, and what is never kept, is in results/dev-loop/replay.md.
Recordings and answers hold third parties' words: only ports, counts, kinds, field names and hashes are printed.
"""
import argparse, collections, contextlib, difflib, fcntl, gzip, hashlib, json, os, re, shutil, subprocess, sys, tarfile, tempfile, time, urllib.parse, zlib

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import dev_loop as loop            # noqa: E402
import elastic_pool                # noqa: E402
import replay_pass as rp           # noqa: E402

COUNTED = ('middleware/runtime', 'emu', 'q2', 'q3')      # every folder of the repository a replay loads from, as the runtime bundle lays it out: all their files are in the key, but the tests
FORMAT = 1      # raised when what is stored, or what the key is made of, changes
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
Answer = collections.namedtuple('Answer', 'packed replayed note')      # `packed` is None for a replay that failed, and `note` then says how
Planned = collections.namedtuple('Planned', 'recording keys plans inputs')      # `keys` is {side: key}, `plans` the copied plans file or None, `inputs` what was hashed where it lies
Job = collections.namedtuple('Job', 'side recording plans inputs')      # one replay to be made


class Refused(Exception): pass


def sha(data): return hashlib.sha256(data).hexdigest()


def file_hash(path):
    with open(path, 'rb') as f: return hashlib.file_digest(f, 'sha256').hexdigest()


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


def hashes_under(root):
    """{path: hash} of every file under `root` but what Python compiled."""
    found = {}
    for folder, dirs, names in os.walk(root, followlinks=True):
        dirs[:] = [d for d in dirs if d != '__pycache__']
        for name in names:
            path = os.path.join(folder, name)
            if not name.endswith('.pyc'): found[os.path.relpath(path, root)] = file_hash(path)
    return found


def tree_hash(hashes): return sha(json.dumps(sorted(hashes.items())).encode())


def key_of(side, bundle, recording, plans, args=REPLAY_ARGS):
    """What an answer is remembered by: everything that can change it."""
    return sha(json.dumps({'format': FORMAT, 'tree': tree_hash(side.hashes), 'bundle': bundle, 'recording': recording, 'args': list(args), 'plans': plans}, sort_keys=True).encode())


# ---- the answers that are kept

def private(folder):
    os.makedirs(folder, mode=0o700, exist_ok=True); os.chmod(folder, 0o700)
    return folder


def answer_path(store, key): return os.path.join(store, f'{key}.answer')


def recall(store, key):
    """The packed answer of `key`, or None: none is kept, or the file is not what was written."""
    path = answer_path(store, key)
    try:
        with open(path, 'rb') as f: digest, _, packed = f.read().partition(b'\n')
        if digest.decode('ascii', 'replace') != sha(packed): return None
        os.utime(path)      # used now: the last to be removed
    except FileNotFoundError: return None
    return packed


def remember(store, key, packed):
    handle, temporary = tempfile.mkstemp(dir=store, suffix='.writing')
    with os.fdopen(handle, 'wb') as f: f.write(sha(packed).encode() + b'\n' + packed)
    os.replace(temporary, answer_path(store, key))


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

def environment(recording, plans, environ=None):
    """The environment of a replay: nothing of the caller's that the runtime or the emulator reads, and what replay_pass.py sets."""
    clean = {name: value for name, value in (os.environ if environ is None else environ).items() if not name.startswith(CALLER_PREFIXES)}
    env = rp.replay_env(bundle_of(recording), recording.readings, environ=clean, plans=plans)
    if plans is None: env.pop('AE_SWEEP_PLANS', None)      # replay_env takes the recorded ones where it is given none
    return env


def bundle_of(recording): return rp.bundle_of(os.path.dirname(os.path.dirname(recording.readings)), recording.build)


def exception_of(stderr):
    """The type of the exception a traceback ends with, and nothing of its message."""
    last = (stderr.strip().splitlines() or [''])[-1]
    found = re.match(r'(?:[\w]+\.)*(\w*(?:Error|Exception|Exit|Interrupt))\b', last)
    return found.group(1) if found else 'no exception named'


def replay(side, recording, plans, out):
    """(the answer's bytes, None), or (None, what the replay said)."""
    command = [os.path.join(bundle_of(recording), 'python', 'bin', 'python3'), '-I', os.path.join(side.tree, 'middleware', 'runtime', 'replay.py'), recording.path, *REPLAY_ARGS, '--out', out]
    done = subprocess.run(command, capture_output=True, text=True, errors='replace', env=environment(recording, plans))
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


def inputs_of(recording):
    """(the bundle's hash, the recording's): what a replay reads where it lies, and not from a copy."""
    return tree_hash(hashes_under(bundle_of(recording))), file_hash(recording.path)


def answer(store, key, job):
    with locked(store, key):
        packed = recall(store, key)      # another run may have made it while this one waited
        if packed is not None: return Answer(packed, False, None)
        data, said = replay(job.side, job.recording, job.plans, os.path.join(job.side.tree, f'{key}.json'))
        if data is None:
            error = os.path.join(store, f'{key}.error.txt')
            with open(error, 'w', encoding='utf-8') as f: f.write(said)
            return Answer(None, True, f'{said.splitlines()[0]}; in full: {error}')
        if inputs_of(job.recording) != job.inputs: return Answer(None, True, 'the bundle or the recording changed while it was replayed')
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

def recordings_named_by(spec):
    """The recordings of one `--recordings`: <pass>[:<port>,<port>...]."""
    name, ports = spec, set()
    with_ports = re.fullmatch(r'(.*):(\d+(?:,\d+)*)', spec)
    if with_ports: name, ports = with_ports.group(1), {int(port) for port in with_ports.group(2).split(',')}
    kept = os.path.join(loop.loop_home(), 'readings', name)
    readings = os.path.realpath(kept if os.sep not in name and os.path.isdir(kept) else name)
    index = rp.read_index(readings)
    batches = rp.chosen_recordings(readings, index, ports) if ports else {build: {batch: rp.pair(batch) for batch in rp.batches_of(readings, build)} for build in index['builds']}
    found = []
    for build, each in batches.items():
        for batch, workers in each.items():
            pages = rp.pages_of_workers(batch, index.get('bind'))
            found += [Recording(build, readings, batch, worker, path, tuple(sorted(pages.get(worker, ())))) for worker, path in workers.items()]
    return found


def recordings_of(specs):
    found = {}
    for spec in specs or [os.path.join(loop.loop_home(), 'recordings', 'current')]:
        for recording in recordings_named_by(spec): found.setdefault(os.path.realpath(recording.path), recording)
    if not found: raise Refused('there is no recording to replay')
    longest = rp.longest_first([(r.build, r.batch, r.worker, r.path) for r in found.values()])
    return [found[os.path.realpath(task[3])] for task in longest]


def has_its_own_clock(path):
    """Whether the recording kept the runtime's own inputs (its first row is `meta`). An older one is replayed by the real clock, and not twice the same."""
    with gzip.open(path, 'rt', encoding='utf-8') as f: first = next(rp.before_the_cut(f), None)
    return first is not None and json.loads(first).get('k') == 'meta'


def plan_the_run(recordings, sides, use_plans, work):
    """A `Planned` for each recording, in their order. The plans files are copied, so that what was hashed is what is replayed."""
    bundles, plans, planned = {}, {}, []
    for recording in recordings:
        folder = bundle_of(recording)
        if folder not in bundles: bundles[folder] = tree_hash(hashes_under(folder))      # one hash for all its recordings
        if recording.readings not in plans:
            source = os.path.join(recording.readings, rp.SWEEP_PLANS)
            copy = os.path.join(work, f'plans-{len(plans)}.json') if use_plans and os.path.exists(source) else None
            if copy: shutil.copyfile(source, copy)
            plans[recording.readings] = (copy, file_hash(copy) if copy else None)
        copy, plans_hash = plans[recording.readings]
        inputs = bundles[folder], file_hash(recording.path)
        planned.append(Planned(recording, {name: key_of(side, *inputs, plans_hash) for name, side in sides.items()}, copy, inputs))
    return planned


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
    say(f"recordings: {counts['same']} same, {counts['different']} different, {counts['failed']} failed; pages: {pages}; answers: {len(answers) - replayed} remembered, {replayed} replayed; {seconds:.0f} seconds")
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
            if packed is None: missing[key] = Job(sides[name], each.recording, each.plans, each.inputs)
            else: answers[key] = Answer(packed, False, None)
    return answers, missing


def replay_missing(store, missing):
    width = int(os.environ.get('ATOMAUT_BUDGET_JOBS') or os.cpu_count() or 2)
    done, _ = elastic_pool.run(list(missing), lambda key: answer(store, key, missing[key]), max(1, width), ask=elastic_pool.board())
    return done


def compare(a, work, store, started):
    """The exit status, or None where there is something to replay and no lease yet."""
    sides = {name: export(spec, os.path.join(work, name)) for name, spec in (('base', a.base), ('other', a.other or REPO))}
    recordings = recordings_of(a.recordings)
    old = [name_of(r) for r in recordings if not has_its_own_clock(r.path)]
    if old: raise Refused('recorded without the runtime\'s own clock, so a replay is not twice the same: ' + '; '.join(old))
    planned = plan_the_run(recordings, sides, not a.no_plans, work)
    answers, missing = look_up(store, planned, sides)
    if missing:
        if lease_to_ask(os.environ): return None
        print(f'== {len(missing)} answers to replay, {len(answers)} remembered', flush=True)
        answers.update(replay_missing(store, missing))
    status = report(planned, answers, time.monotonic() - started)
    tidy(store, set(answers))
    return status


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('base'); ap.add_argument('other', nargs='?'); ap.add_argument('--recordings', action='append'); ap.add_argument('--no-plans', action='store_true')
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
        sys.stdout.flush()
        os.execve(atomaut, [atomaut, 'budget', 'run', '--elastic', '--name=compare-replays', '--', sys.executable, os.path.abspath(__file__), *argv], {**os.environ, BUDGETED: '1'})
    return status


if __name__ == '__main__': sys.exit(main(sys.argv[1:]))
