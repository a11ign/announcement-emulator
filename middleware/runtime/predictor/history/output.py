"""Where the history goes (A11-1137): a folder of the caller's, a file for each process in it, and how the files are read back. The rows hold page text, so the folder is private and never in a git checkout (ADR 0047)."""
import json, os, sys


class HistoryError(Exception): pass


def checkout_of(path):
    """The git checkout that holds `path`, which need not exist yet, or None."""
    while True:
        if os.path.exists(os.path.join(path, '.git')): return path
        if os.path.dirname(path) == path: return None
        path = os.path.dirname(path)


def private_folder(path):
    """`path`, made with mode 0700 where it does not exist. Refused inside a git checkout, where page text could be committed."""
    folder = os.path.realpath(path)
    checkout = checkout_of(folder)
    if checkout: raise HistoryError(f'AE_HISTORY={path} is inside the git checkout {checkout}: the history holds page text, so name a folder outside it')
    if not os.path.isdir(folder): os.makedirs(folder, mode=0o700, exist_ok=True)
    return folder


def role():
    """Which of the runtime's processes this one is, for its file's name."""
    return 'sweeper' if os.path.basename(sys.argv[0] if sys.argv else '') == 'sweeper.py' else 'runtime'


class Output:
    """The file of one process: a row for each phrase, and after it what was learned of a row's outcome later (`update`)."""
    def __init__(self, folder):
        folder, name, used = private_folder(folder), f'{role()}-{os.getpid()}', 0
        path = os.path.join(folder, f'{name}.jsonl')
        while os.path.exists(path):      # a process number comes round again, and its file holds another run's rows
            used += 1; path = os.path.join(folder, f'{name}-{used}.jsonl')
        self.file = os.fdopen(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), 'w', buffering=1, encoding='utf-8')
        self.rows = 0

    def row(self, row):
        """Writes a row, and answers the number it is updated by."""
        self.rows += 1
        self.write({'n': self.rows, **row})
        return self.rows

    def update(self, number, outcome): self.write({'update': number, 'outcome': outcome})

    def end(self):
        """No row is written after this."""
        self.file = None

    def write(self, line):
        """A write that fails ends the history, and not the run."""
        if self.file is None: return
        try: self.file.write(json.dumps(line, sort_keys=True, separators=(',', ':'), default=repr) + '\n')
        except (OSError, ValueError) as e:
            self.file = None
            print(f'history: ended: {type(e).__name__}: {e}', file=sys.stderr, flush=True)


def rows_of(path):
    """The rows of one file, each with the last outcome told of it. A line that a killed process cut short is left out."""
    rows = {}
    with open(path, encoding='utf-8') as f:
        for line in f:
            if not line.endswith('\n'): break
            said = json.loads(line)
            if 'update' in said: rows[said['update']]['outcome'] = said['outcome']
            else: rows[said['n']] = said
    return list(rows.values())


def read(folder):
    """{role: rows} of every file of the folder, the processes of a role by their number. The numbers differ between two runs of the same recording; the rows do not."""
    found = {}
    for name in sorted(os.listdir(folder), key=lambda name: (len(name), name)):
        if name.endswith('.jsonl') and (rows := rows_of(os.path.join(folder, name))): found.setdefault(name.split('-', 1)[0], []).extend(rows)
    return found
