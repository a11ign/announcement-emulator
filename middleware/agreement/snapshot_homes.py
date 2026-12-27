"""A11-1059: what the page server and its callers share about the homes of saved pages: the folders rounds.txt names, the ports a home's serve.json records, and the lock that one start of a home at a time takes.
The standing server loads this and not dev_loop.py or page_ports.py: the follower restarts it for a change of any file it loaded, and those two change often.

    python3 snapshot_homes.py standing <home>      exit 0 where the standing server serves that home now, else 1"""
import contextlib, fcntl, json, os, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import served_by      # noqa: E402

SNAPSHOT_TOKEN = 'snapshots='      # as dev_loop.py reads a line of rounds.txt: a test holds the two equal
STARTING = 'start.lock'


def shared_folder():
    """Where every home of saved pages is, as dev_loop.sh looks them up."""
    return os.path.join(os.path.expanduser('~'), '.local', 'share', 'a11ign')


def rounds(rounds_file):
    """[(round folder under middleware/, the folder `snapshots=` names or None)] in the file's order. Raises ValueError for a folder that is not one name."""
    found = []
    with open(rounds_file, encoding='utf-8') as f:
        for line in f:
            fields = line.split()
            if not fields or fields[0].startswith('#'): continue
            folder = next((field[len(SNAPSHOT_TOKEN):] for field in fields[1:] if field.startswith(SNAPSHOT_TOKEN)), None)
            if folder is not None and (folder in ('', '.', '..') or '/' in folder): raise ValueError(f'{SNAPSHOT_TOKEN}{folder}: a snapshot folder is one name under ~/.local/share/a11ign')
            found.append((os.path.normpath(fields[0]), folder))
    return found


def extra_homes(rounds_file, first):
    """The homes rounds.txt names beside the home `first`, each once. None where `first` is not itself one of the shared homes: a server over a home of a test's or a ticket's own never takes the shared ones."""
    named = dict.fromkeys(folder for _, folder in rounds(rounds_file) if folder)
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
