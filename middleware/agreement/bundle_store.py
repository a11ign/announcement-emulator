"""A11-1032: a replay runs from a copy of the bundle that nothing re-installs under it. `dev_loop.sh` deletes and installs the bundle of its home as a reading starts, so both replay tools take the bundle into a store
beside `replay-answers`, shared by all runs, and use that:

    <store>/<hash>/        a plain copy of one bundle; <hash> is the bundle's hash, the one an answer's key already has
    <store>/locks/<hash>   held shared for as long as a run uses the entry: the kernel lets it go however the run ends
    <store>/store.lock     held exclusively while an entry is checked, copied or removed

    with bundle_store.held() as store:
        folder, digest = store.take(home, build, replay_pass.bundle_of)

What a bundle holds is asked here too (A11-1241): a recorded pass's own bundle may be older than a tree that replays with it.

On leaving, the least recently used entries go until the store holds no more than STORE_LIMIT, but never one that a run holds."""
import contextlib, fcntl, glob, hashlib, json, os, shutil, sys, time

STORE = '~/.local/share/a11ign/replay-bundles'
STORE_LIMIT = 2 * 1024 ** 3
SOURCE_WAIT = 120      # seconds a run waits while a build is putting the bundle of its home in place
CHANGED_TRIES = 3      # of a source that changed while it was copied, with no build to wait for
INSTALLED = '~/.local/share/a11ign/*/cache/{}/*-linux-x64'      # the bundles installed on this host, for one browser build
TRACED = ('nvda-src/', 'python/')      # of a keep list: what is the bundle's own. The rest is the tree's
MATHCAT = tuple(f'nvda-src/include/nvda-mathcat/assets/{name}' for name in ('libmathcat_py.so', 'Rules'))      # opened from Rust, which no trace sees (lean.py, ALWAYS)


class Damaged(SystemExit): pass      # an entry that is not what its name says and that another run holds: waiting for a build does not help


class Changing(OSError): pass      # the source is not the same from one look to the next


def file_hash(path):
    with open(path, 'rb') as f: return hashlib.file_digest(f, 'sha256').hexdigest()


def hashes_under(root):
    """{path: hash} of every file under `root` but what Python compiled."""
    found = {}
    for folder, dirs, names in os.walk(root, followlinks=True):
        dirs[:] = [d for d in dirs if d != '__pycache__']
        for name in names:
            path = os.path.join(folder, name)
            if not name.endswith('.pyc'): found[os.path.relpath(path, root)] = file_hash(path)
    return found


def tree_hash(hashes): return hashlib.sha256(json.dumps(sorted(hashes.items())).encode()).hexdigest()


def private(folder):
    os.makedirs(folder, mode=0o700, exist_ok=True); os.chmod(folder, 0o700)
    return folder


def bundle_hash(folder):
    hashes = hashes_under(folder)
    if not hashes: raise Changing(f'{folder} holds no file')      # it went after it was found
    return tree_hash(hashes)


@contextlib.contextmanager
def store_lock(store):
    with open(os.path.join(store, 'store.lock'), 'a') as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        yield


def entry_lock(store, digest): return open(os.path.join(private(os.path.join(store, 'locks')), digest), 'a')


def remove_unheld(store, digest):
    """Removes an entry that no run holds, and says whether it did. Only under `store_lock`, so that nobody takes it meanwhile."""
    with entry_lock(store, digest) as lock:
        try: fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError: return False
        shutil.rmtree(os.path.join(store, digest))
        os.remove(lock.name)
    return True


def copy_whole(source, entry, digest):
    """`source` copied to `entry`, which appears only once the copy and the source both still give `digest`. Times of modification (Python checks a .pyc against its source's), links and .pyc files are kept."""
    writing = entry + '.writing'
    shutil.rmtree(writing, ignore_errors=True)
    try:
        shutil.copytree(source, writing, symlinks=True)
        if not (bundle_hash(writing) == digest == bundle_hash(source)): raise Changing(f'{source} changed while it was copied')
        os.rename(writing, entry)
    finally: shutil.rmtree(writing, ignore_errors=True)


def needed_by(keep_list, starts_mathcat):
    """The paths a tree needs of a bundle: what its keep list (the text of middleware/bundle/keep/linux-x64.txt) names of NVDA and Python, and MathCAT's assets where the tree starts it. None needed with no list."""
    if keep_list is None: return set()
    listed = {line.strip() for line in keep_list.splitlines() if line.strip().startswith(TRACED)}
    return listed | set(MATHCAT if starts_mathcat else ())


def lacks(folder, needed):
    """The paths of `needed` that the bundle `folder` does not hold, sorted. A `.py` is also held by its `.pyc` (lean.py ships the standard library so)."""
    def held(name):
        path = os.path.join(folder, name)
        return os.path.exists(path) or (name.endswith('.py') and os.path.exists(path + 'c'))
    return sorted(name for name in needed if not held(name))


def identity(folder):
    """(NVDA's commit, Python's version) of a bundle, as its bundle.json says; None where it does not."""
    try:
        with open(os.path.join(folder, 'bundle.json'), encoding='utf-8') as f: told = json.load(f)
        return told['nvda']['commit'], told['python']
    except (OSError, ValueError, KeyError, TypeError): return None


def home_of(bundle):
    """The loop's home of an installed bundle (`<home>/cache/<build>/<version>-linux-x64`)."""
    return os.path.dirname(os.path.dirname(os.path.dirname(bundle)))


def installed(build):
    """The bundles of the browser build `build` on this host, the newest first, without those of a home whose bundle is being built."""
    found = []
    for folder in glob.glob(os.path.expanduser(INSTALLED.format(glob.escape(build)))):
        if os.path.exists(os.path.join(home_of(folder), 'build.unfinished')): continue
        with contextlib.suppress(OSError): found.append((os.path.getmtime(folder), folder))      # a reading may delete one while it is looked at
    return [folder for _, folder in sorted(found, reverse=True)]


class Store:
    def __init__(self, folder):
        self.folder, self.taken, self.locks = folder, {}, []

    def take(self, home, build, find):
        """(the entry's folder, the bundle's hash) of the bundle `find(home, build)` names. The home is looked at once in a run."""
        if (home, build) not in self.taken: self.taken[home, build] = self._take_when_whole(home, build, find)
        return self.taken[home, build]

    def _take_when_whole(self, home, build, find):
        marker = os.path.join(home, 'build.unfinished')      # dev_loop.sh keeps it during a build
        until, changed = time.monotonic() + SOURCE_WAIT, 0
        while True:
            building = os.path.exists(marker)      # before the look: a build that ends during it leaves no marker
            try: return self._take(find(home, build))
            except Damaged: raise
            except (SystemExit, OSError) as e:
                changed += isinstance(e, Changing)
                may_clear = building or os.path.exists(marker) or (isinstance(e, Changing) and changed < CHANGED_TRIES)
                if time.monotonic() >= until or not may_clear: raise
            time.sleep(1)

    def _take(self, source):
        with store_lock(self.folder):
            digest = bundle_hash(source)
            entry = os.path.join(self.folder, digest)
            if os.path.isdir(entry) and tree_hash(hashes_under(entry)) != digest and not remove_unheld(self.folder, digest):
                raise Damaged(f'bundle_store: {entry} is not what its name says, and another run holds it: remove it once that run has ended')
            if not os.path.isdir(entry): copy_whole(source, entry, digest)
            os.utime(entry)      # used now: the last to be removed
            lock = entry_lock(self.folder, digest); self.locks.append(lock)
            fcntl.flock(lock, fcntl.LOCK_SH)
        return entry, digest

    def close(self):
        for lock in self.locks: lock.close()


def size_of(folder):
    return sum(os.lstat(os.path.join(path, name)).st_size for path, _, names in os.walk(folder) for name in names)


def tidy(store, limit=STORE_LIMIT):
    """Removes what a stopped copy left, then the least recently used entries until the store holds no more than `limit` bytes. An entry a run holds stays, even if the store then stays above the limit."""
    with store_lock(store):
        kept = []
        for entry in os.scandir(store):
            if not entry.is_dir() or entry.name == 'locks': continue
            if entry.name.endswith('.writing'): shutil.rmtree(entry.path)      # whoever writes holds store.lock: this one is left over
            else: kept.append((entry.stat().st_mtime, entry.name, size_of(entry.path)))
        held_bytes = sum(size for _, _, size in kept)
        for _, digest, size in sorted(kept):
            if held_bytes <= limit: break
            if remove_unheld(store, digest): held_bytes -= size


@contextlib.contextmanager
def held(limit=STORE_LIMIT):
    """The store for one run: what it takes is held until the end, and the store is tidied then, also after a failure."""
    store = Store(private(os.path.expanduser(STORE)))
    try: yield store
    finally:
        store.close()
        try: tidy(store.folder, limit)
        except OSError as e: print(f'bundle_store: not tidied: {e}', file=sys.stderr)      # the run's own result stands
