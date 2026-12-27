"""A11-1062: pass_scope.sh's, as a pass starts. Where the settings name an address it makes the pass's folder of events, starts the sender in a scope of its own (a pass kills all that is in its own group) and prints
the folder. The sender holds none of the caller's descriptors: the exam's shell holds the reading locks. Nothing here waits for the sender, and nothing it cannot do ends the pass."""
import json, os, subprocess, sys, tempfile, time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from monitor import events, settings      # noqa: E402

PACKAGE = os.path.join(HERE, '..', '..', 'package.json')
STATE_HOME = os.path.join('~', '.local', 'share', 'a11ign', 'foresay-monitor')


def state_home(): return os.environ.get('FORESAY_MONITOR_HOME') or os.path.expanduser(STATE_HOME)      # the second: a test's own folder


def tree():
    """The Foresay version and the commit of the tree that reads."""
    try:
        with open(PACKAGE, encoding='utf-8') as f: version = json.load(f)['version']
    except (OSError, ValueError, KeyError): version = 'unknown'
    try: commit = subprocess.run(['git', '-C', HERE, 'rev-parse', '--short=10', 'HEAD'], capture_output=True, text=True, timeout=5, check=True).stdout.strip()
    except (OSError, subprocess.SubprocessError): commit = 'unknown'
    return {'version': version, 'commit': commit}


def new_pass(home):
    passes = os.path.join(home, 'passes'); os.makedirs(passes, exist_ok=True)
    folder = tempfile.mkdtemp(prefix=f'{int(time.time())}-', dir=passes)
    with open(os.path.join(folder, 'tree.jsonl'), 'w', encoding='utf-8') as f: f.write(json.dumps({'e': 'tree', 't': time.time(), **tree()}) + '\n')
    return folder


def start_sender():
    env = {k: v for k, v in os.environ.items() if k != events.FOLDER}
    env.setdefault('XDG_RUNTIME_DIR', f'/run/user/{os.getuid()}')
    command = ['systemd-run', '--user', '--scope', '--quiet', '--collect', sys.executable, os.path.join(HERE, 'send.py')]
    subprocess.Popen(command, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True, close_fds=True, env=env, cwd='/')


def main():
    if not settings.load(): return 0
    try:
        folder = new_pass(state_home())
        start_sender()
    except OSError as e:
        print(f'foresay monitor: this pass reports nothing ({e})', file=sys.stderr)
        return 0
    print(folder)
    return 0


if __name__ == '__main__': sys.exit(main())
