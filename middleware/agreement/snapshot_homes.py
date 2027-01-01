"""A11-1059: what the page server and its callers share about the homes of saved pages: the folders rounds.txt names, the ports a home's serve.json records, and the lock that one start of a home at a time takes.
The standing server loads this and not dev_loop.py or page_ports.py: the follower restarts it for a change of any file it loaded, and those two change often.

    python3 snapshot_homes.py standing <home>      exit 0 where the standing server serves that home now, else 1"""
import collections, contextlib, fcntl, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import served_by      # noqa: E402

# a line of rounds.txt: `<round dir> [secondary] [asked] [snapshots=<folder>] [kept=<folder>]`, each folder one under ~/.local/share/a11ign
SECONDARY, ASKED = 'secondary', 'asked'
SNAPSHOT_TOKEN, KEPT_TOKEN = 'snapshots=', 'kept='
SNAPSHOT_PARTS, KEPT_PARTS = 2, 3
Round = collections.namedtuple('Round', 'dir secondary asked snapshots kept')
STARTING = 'start.lock'


def shared_folder():
    """Where every home of saved pages is, as dev_loop.sh looks them up."""
    return os.path.join(os.path.expanduser('~'), '.local', 'share', 'a11ign')


def folder_of(fields, token, parts):
    """The folder a line's `token` names, or None where it has none. Raises ValueError for one that is empty, absolute, `.` or `..` anywhere, or of more than `parts` names."""
    folder = next((field[len(token):] for field in fields if field.startswith(token)), None)
    if folder is None: return None
    names = folder.split('/')
    if len(names) > parts or any(name in ('', '.', '..') for name in names): raise ValueError(f'{token}{folder}: a folder under ~/.local/share/a11ign is at most {parts} names')
    return folder


def round_of(line):
    """The Round of one line of rounds.txt, or None for a comment or an empty line."""
    fields = line.split()
    if not fields or fields[0].startswith('#'): return None
    words = fields[1:]
    return Round(os.path.normpath(fields[0]), SECONDARY in words, ASKED in words, folder_of(words, SNAPSHOT_TOKEN, SNAPSHOT_PARTS), folder_of(words, KEPT_TOKEN, KEPT_PARTS))


def rounds(rounds_file):
    """The Rounds of the file, in its order. Raises ValueError for a folder that is refused (`folder_of`)."""
    with open(rounds_file, encoding='utf-8') as f: return [found for found in map(round_of, f) if found]


def extra_homes(rounds_file, first):
    """The homes rounds.txt names beside the home `first`, each once, but those of rounds read only when asked for. None where `first` is not itself one of the shared homes: a server over a home of a test's or a ticket's own never takes the shared ones."""
    named = dict.fromkeys(found.snapshots for found in rounds(rounds_file) if found.snapshots and not found.asked)
    if os.path.dirname(os.path.realpath(first)) != os.path.realpath(shared_folder()): return []
    return [home for home in (os.path.join(shared_folder(), folder) for folder in named) if os.path.realpath(home) != os.path.realpath(first)]


def serve_json(home):
    """What the home's serve.json says, or {} where there is none or it cannot be read."""
    try:
        with open(os.path.join(home, 'serve.json'), encoding='utf-8') as f: return json.load(f)
    except (OSError, ValueError): return {}


def standing_pid(home):
    """The PID of the standing server that serves the home now, or None: a server a reading started does not say that it is standing."""
    server = serve_json(home).get('server') or {}
    return server['pid'] if server.get('standing') and served_by.is_alive(server['pid']) else None


@contextlib.contextmanager
def starting(home, wait=True):
    """One at a time looks at a home's ports and starts its server: two that both found them free would write one serve.json. Raises BlockingIOError where another is at it and `wait` is False."""
    with open(os.path.join(home, STARTING), 'a', encoding='utf-8') as f:
        fcntl.flock(f, fcntl.LOCK_EX | (0 if wait else fcntl.LOCK_NB))
        yield


if __name__ == '__main__': sys.exit(0 if sys.argv[1] == 'standing' and standing_pid(sys.argv[2]) else 1)
