"""The two sides of a comparison: each revision's code copied out, and one run of the replay driver over a copy, with the peak of its processes' memory."""
import collections, glob, json, os, re, shutil, signal, subprocess, sys, tempfile, threading

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
sys.path.append(os.path.join(REPO, 'middleware', 'agreement'))
sys.path.append(os.path.join(REPO, 'middleware', 'runtime'))      # compare_replays reads page_rows from it
import compare_replays      # noqa: E402
from bundle_store import hashes_under, tree_hash      # noqa: E402

INPUTS = os.path.join(HERE, 'inputs')
ACCEPTED = 'middleware/benchmark/accepted'
SAMPLE_SECONDS = 0.05

Side = collections.namedtuple('Side', 'spec tree hashes commit layout')      # `layout`: the Python and NVDA it runs with


class Failed(Exception): pass


class DidNotFinish(Exception): pass      # args: the limit a run reached, in seconds


def git(folder, *args):
    done = subprocess.run(['git', '-C', folder, *args], capture_output=True, text=True)
    return done.stdout.strip() if done.returncode == 0 else None


def export(spec, into, layout):
    """The side `spec` (a commit, a checkout's folder, or a plain copy of one) copied into `into`."""
    into = os.path.realpath(into)
    try:
        if os.path.isdir(spec) and git(spec, 'rev-parse', '--show-toplevel') != os.path.realpath(spec):
            for folder in compare_replays.COUNTED: shutil.copytree(os.path.join(spec, folder), os.path.join(into, folder), ignore=shutil.ignore_patterns('__pycache__'))
        else: compare_replays.export(spec, into)
    except (compare_replays.Refused, OSError) as e: raise Failed(f'{spec}: {e}') from e
    if os.path.isdir(spec):
        head = git(spec, 'rev-parse', 'HEAD')
        commit = f'{head}+changes' if head and git(spec, 'status', '--porcelain') else head
    else: commit = git(REPO, 'rev-parse', f'{spec}^{{commit}}')
    return Side(spec, into, hashes_under(into), commit, layout)


def accepted_names(spec):
    if os.path.isdir(spec): return {os.path.basename(path) for path in glob.glob(os.path.join(spec, ACCEPTED, '*.json'))}
    return {os.path.basename(path) for path in (git(REPO, 'ls-tree', '--name-only', spec, f'{ACCEPTED}/') or '').split()}


def accepted(base, candidate):
    """The limits the candidate accepts and the base does not have: a file counts only in the pull request that adds it."""
    found = []
    for name in sorted(accepted_names(candidate) - accepted_names(base)):
        if not name.endswith('.json'): continue
        if os.path.isdir(candidate):
            with open(os.path.join(candidate, ACCEPTED, name), encoding='utf-8') as f: text = f.read()
        else: text = git(REPO, 'show', f'{candidate}:{ACCEPTED}/{name}')
        entry = json.loads(text)
        found.extend({**each, 'file': name} for each in (entry if isinstance(entry, list) else [entry]))
    return found


# ---- the layout: the bundle's Python and NVDA's source, which both sides run with

def nvda_pin(folder):
    with open(os.path.join(folder, 'pins.env'), encoding='utf-8') as f: return re.search(r'^NVDA_REV=(\w+)', f.read(), re.M).group(1)


def layout_nvda(layout):
    try:
        with open(os.path.join(layout, 'bundle.json'), encoding='utf-8') as f: return json.load(f)['nvda']['commit']
    except (OSError, ValueError, KeyError): return None


def find_layout(given, environ=os.environ):
    """The layout to run with: the one named, else the installed runtime bundle that holds the NVDA this checkout pins."""
    named = given or environ.get('EMU_DOWNLOADS') or environ.get('ANNOUNCEMENT_EMULATOR_BUNDLE')
    if not named:
        installed = glob.glob(os.path.expanduser('~/.cache/announcement-emulator/*'))
        named = next((path for path in sorted(installed) if layout_nvda(path) == nvda_pin(REPO)), None)
    if not named or not os.path.exists(os.path.join(named, 'python', 'bin', 'python3')):
        raise Failed('no layout with the bundle\'s Python and NVDA: make one with `middleware/bundle/build.sh linux-x64 <folder> --full-dir <layout> --layout-only` and give it as --layout <layout>')
    return os.path.realpath(named)


# ---- one run

def processes():
    """{process: [its children]} and {process: bytes held}: `Pss` where the kernel gives it, which counts a shared page once, else RSS."""
    children, held = collections.defaultdict(list), {}
    if os.path.isdir('/proc/self'):
        for entry in os.listdir('/proc'):
            if not entry.isdigit(): continue
            try:
                with open(f'/proc/{entry}/stat', encoding='utf-8', errors='replace') as f: parent = int(f.read().rsplit(')', 1)[1].split()[1])
            except (OSError, ValueError, IndexError): continue      # it has ended
            children[parent].append(int(entry))
        return children, None
    for line in subprocess.run(['ps', '-A', '-o', 'pid=,ppid=,rss='], capture_output=True, text=True).stdout.splitlines():
        pid, parent, rss = map(int, line.split())
        children[parent].append(pid); held[pid] = rss * 1024
    return children, held


def rollup(pid, *names):
    """The bytes of each of the named lines of a process's `smaps_rollup`; 0 for one it does not give."""
    found = dict.fromkeys(names, 0)
    try:
        with open(f'/proc/{pid}/smaps_rollup', encoding='utf-8') as f:
            for line in f:
                name = line.split(':', 1)[0]
                if name in found: found[name] = int(line.split()[1]) * 1024
    except (OSError, IndexError, ValueError): pass      # it has ended
    return [found[name] for name in names]


def held_and_own(pid):
    """(the bytes a process holds in memory, its own bytes that are no file's). The second counts what the host has swapped out: without that, a busy host reads less than the process holds."""
    held, anonymous, swapped = rollup(pid, 'Pss', 'Pss_Anon', 'SwapPss')
    return held, anonymous + swapped


def memory_method(): return 'Pss of /proc/<pid>/smaps_rollup' if os.path.exists('/proc/self/smaps_rollup') else 'RSS from ps (shared pages counted once for each process)'


def gives_anonymous():
    """Whether the kernel says how much of a process's share is its own memory and no file's, which no process beside it changes."""
    try:
        with open('/proc/self/smaps_rollup', encoding='utf-8') as f: return any(line.startswith('Pss_Anon:') for line in f)
    except OSError: return False


def tree_of(root, children):
    pids, found = [root], []
    while pids:
        pid = pids.pop(); pids.extend(children.get(pid, ())); found.append(pid)
    return found


def held_by_tree(root):
    """(the bytes the process and its children hold, those of them that are anonymous)."""
    children, held = processes()
    pids = tree_of(root, children)
    if held is not None: return sum(held.get(pid, 0) for pid in pids), 0
    found = [held_and_own(pid) for pid in pids]
    return sum(all_of for all_of, _ in found), sum(own for _, own in found)


def kill_tree(root):
    """Ends a process and everything under it: a run ended by the clock must leave nothing working on the host."""
    for pid in tree_of(root, processes()[0]):
        try: os.kill(pid, signal.SIGKILL)
        except OSError: pass


class Peak:
    """The most a process and its children held at once, sampled: a spike between two samples is missed."""
    def __init__(self, pid):
        self.pid, self.bytes, self.anonymous, self.ended = pid, 0, 0, threading.Event()
        self.thread = threading.Thread(target=self._sample, daemon=True); self.thread.start()

    def _sample(self):
        while not self.ended.is_set():
            held, anonymous = held_by_tree(self.pid)
            self.bytes, self.anonymous = max(self.bytes, held), max(self.anonymous, anonymous)
            self.ended.wait(SAMPLE_SECONDS)

    def stop(self):
        self.ended.set(); self.thread.join()


def drive(mode, side, cases, inputs=INPUTS, limit=None):
    """One run of the replay driver over a side, refused when what it loaded is not the side's code."""
    python = os.path.join(side.layout, 'python', 'bin', 'python3')
    environ = {'PATH': os.environ.get('PATH', ''), 'HOME': os.environ.get('HOME', ''), 'EMU_DOWNLOADS': side.layout, 'PYTHONHASHSEED': '0', 'PYTHONUTF8': '1'}
    with tempfile.TemporaryDirectory(prefix='benchmark-run-') as work:
        out = os.path.join(work, 'out.json')
        with open(os.path.join(work, 'log'), 'w+', encoding='utf-8') as log:
            child = subprocess.Popen([python, '-s', '-P', '-B', os.path.join(HERE, 'replay_driver.py'), mode, side.tree, inputs, out, *cases], env=environ, stdout=log, stderr=log)
            peak = Peak(child.pid) if mode in ('time', 'once') else None
            try: code = child.wait(timeout=limit)
            except subprocess.TimeoutExpired: raise DidNotFinish(limit) from None
            finally:
                if peak: peak.stop()
                if child.poll() is None: kill_tree(child.pid)
            log.seek(0)
            if code: raise Failed(f'{side.spec}: the run exited {code}:\n{log.read()[-3000:]}')
        with open(out, encoding='utf-8') as f: found = json.load(f)
    check_loaded(side, found)
    return {**found, 'peakBytes': peak.bytes if peak else None, 'peakAnonBytes': (peak.anonymous or None) if peak else None}


def check_loaded(side, found):
    """The run must have run the side it claims to be."""
    other = [path for path, digest in found['loaded'].items() if side.hashes.get(path) != digest]
    if other or found['elsewhere'] or not any(path.startswith('middleware/runtime/') for path in found['loaded']):
        raise Failed(f'{side.spec}: the run did not load this side\'s code: {[*other, *found["elsewhere"]][:5]}')


def identity(side): return {'spec': side.spec, 'commit': side.commit, 'hash': tree_hash(side.hashes)}
