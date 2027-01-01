"""What the short comparison keeps of a base (A11-1231), so that it is not measured again: its counts, its predicted words and its peak memory, by case. **Processor time and wall time are never kept**: they move with
the load of the host, and a kept half would show a change that is only the load.

The key holds everything that could change what is kept, so that nothing is read out of date. An entry is a file of the host's own, in a folder no other user reads."""
import hashlib, json, os, tempfile, time

from bundle_store import file_hash, private, tree_hash      # on the path `sides` added

STORE = '~/.local/share/a11ign/benchmark-bases'
STORE_LIMIT = 50      # entries; the least recently used go
COUNTS, RUN = 'counts', 'run'      # what an entry holds of a case: a count of it, or a timed run's memory and words


def layout_hash(layout):
    """A hash of every file of a layout but what Python compiled. A link is hashed as where it points: a full layout holds some that point at nothing."""
    found = {}
    for folder, dirs, names in os.walk(layout):
        dirs[:] = [name for name in dirs if name != '__pycache__']
        for name in [*names, *(name for name in dirs if os.path.islink(os.path.join(folder, name)))]:
            path = os.path.join(folder, name)
            if not name.endswith('.pyc'): found[os.path.relpath(path, layout)] = os.readlink(path) if os.path.islink(path) else file_hash(path)
    return tree_hash(found)


def key_of(**parts):
    """The key of one entry: a hash of all its parts, by name."""
    return hashlib.sha256(json.dumps(parts, sort_keys=True).encode()).hexdigest()


class Store:
    def __init__(self, folder=None, fresh=False):
        self.folder, self.fresh = os.path.expanduser(folder or STORE), fresh      # `fresh`: what is kept is not read, and is written anew

    def _path(self, key): return os.path.join(self.folder, f'{key}.json')

    def read(self, key):
        """{when: the date it was measured, value}, or None."""
        if self.fresh: return None
        try:
            with open(self._path(key), encoding='utf-8') as f: found = json.load(f)
            os.utime(self._path(key))      # used now: the last to go
        except (OSError, ValueError): return None
        return found

    def write(self, key, value):
        """Keeps `value`. A store that cannot be written costs the next call a measurement, and this one nothing."""
        try:
            private(self.folder)
            handle, writing = tempfile.mkstemp(dir=self.folder, suffix='.writing')
            with os.fdopen(handle, 'w', encoding='utf-8') as f: json.dump({'when': time.strftime('%Y-%m-%d %H:%M'), 'value': value}, f)
            os.replace(writing, self._path(key))
            self._trim()
        except OSError as e: print(f'compare: the base could not be kept: {e}', flush=True)

    def _trim(self):
        entries = [os.path.join(self.folder, name) for name in os.listdir(self.folder) if name.endswith('.json')]
        for path in sorted(entries, key=used_at, reverse=True)[STORE_LIMIT:]:
            try: os.remove(path)
            except FileNotFoundError: pass      # another comparison removed it


def used_at(path):
    try: return os.path.getmtime(path)
    except OSError: return 0.0
