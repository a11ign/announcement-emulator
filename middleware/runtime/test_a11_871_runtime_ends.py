"""A11-871: a killed run leaves no process. The end of its input is all that a process of the runtime's hears of a parent that was killed, so each one ends a short while after it, whatever it is doing: the runtime in a drain,
its sweeper in the middle of a sweep, a page reader in the middle of a read.

Each test kills a stand-in for the parent with SIGKILL, or cuts the input short, and waits for the process numbers it collected before. Most tests stand in for NVDA's side; the last ones run the real runtime, its sweeper and
its readers, and are skipped where NVDA is missing."""
import json, os, pathlib, queue, signal, subprocess, sys, tempfile, threading, time, unittest, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import main, page_reader, sweeper
from test_fast_close import FakeBrowser, RunningBrowser
from test_main import free_port
from test_replay import DOWNLOADS, HAVE, PYTHON
from test_sweeper import REAL_MAIN

GONE_WITHIN = 5      # seconds after the kill (the ticket's Decision)

# A stand-in for the process that started `argv[1]` (a command, as JSON): it says the child's number, passes its own input on to it and what it says back.
PARENT = r"""
import json, subprocess, sys, threading
child = subprocess.Popen(json.loads(sys.argv[1]), stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
print(json.dumps({'pid': child.pid}), flush=True)
def relay():
    for line in child.stdout: sys.stdout.write(line); sys.stdout.flush()
threading.Thread(target=relay, daemon=True).start()
for line in sys.stdin: child.stdin.write(line); child.stdin.flush()
"""

# The real `main.main`, without sweeps, with a stand-in for the predictor whose `finish` writes `argv[2]` and does not return: a drain that is waiting for what does not come.
STUCK_IN_A_DRAIN = r"""
import runpy, sys, time, types
mark = sys.argv[2]
class Predictor:
    def __init__(self, *a, **how): self.sweeping = {}
    def settle_events(self, now): pass
    def settle_states(self, now, reading=False): pass
    def awaiting_tree(self, now): return False
    def run_sweep(self): return False
    def finish(self):
        open(mark, 'w').close(); time.sleep(60)
sys.modules['predictor.predictor'] = types.SimpleNamespace(Predictor=Predictor)
main = sys.argv[1]; sys.argv = [main, '--port', '0', '--no-sweeps']
runpy.run_path(main, run_name='__main__')
"""


def until(condition, limit):
    deadline = time.time() + limit
    while not (found := condition()) and time.time() < deadline: time.sleep(0.02)
    return found


def alive(pid):
    try: os.kill(pid, 0)
    except ProcessLookupError: return False
    return True


def kill(pids):
    for pid in pids:
        try: os.kill(pid, signal.SIGKILL)
        except ProcessLookupError: pass


class Killable(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup); self.folder = pathlib.Path(folder.name)
        self.pids = []; self.addCleanup(lambda: kill(self.pids))      # what a failure left running

    def under_a_parent(self, command, env=None):
        """`command`, started by a stand-in parent: the parent, the child's number, and the lines the child says."""
        parent = subprocess.Popen([sys.executable, '-c', PARENT, json.dumps(command)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env=env)
        self.addCleanup(parent.wait); self.addCleanup(parent.kill); self.addCleanup(parent.stdin.close)
        said = queue.Queue()
        def read():
            with parent.stdout:
                for line in parent.stdout: said.put(json.loads(line))
        threading.Thread(target=read, daemon=True).start()
        pid = said.get(timeout=30)['pid']; self.pids.append(pid)
        return parent, pid, said

    def say(self, process, line):
        process.stdin.write(line + '\n'); process.stdin.flush()

    def wait_for_file(self, path):
        self.assertTrue(until(path.exists, 30), f'{path.name} was never written')

    def assert_gone(self, pids, since):
        left = lambda: [pid for pid in pids if alive(pid)]
        until(lambda: not left(), since + GONE_WITHIN - time.time())
        self.assertEqual(left(), [], f'still running {GONE_WITHIN} s after the kill')

    def killed(self, process):
        process.kill(); process.wait()
        return time.time()


class AProcessWhoseParentIsKilled(Killable):
    def test_a_runtime_in_a_drain_ends(self):
        mark = self.folder / 'draining'
        parent, pid, _ = self.under_a_parent([sys.executable, '-c', STUCK_IN_A_DRAIN, os.path.join(HERE, 'main.py'), str(mark)])
        self.say(parent, json.dumps({'cmd': 'drain', 'id': 1})); self.wait_for_file(mark)
        self.assert_gone([pid], self.killed(parent))

    def test_a_sweeper_in_the_middle_of_a_sweep_ends_and_does_what_was_registered_for_its_end(self):
        ended = self.folder / 'ended'
        parent, pid, _ = self.under_a_parent([sys.executable, '-c', REAL_MAIN, str(ended), '60', HERE])
        self.say(parent, json.dumps({'id': 1, 'snap': {}})); self.wait_for_file(ended.with_name('ended.pressing'))
        self.assert_gone([pid], self.killed(parent))
        self.assertTrue(ended.exists(), "NVDA's configuration directory is left behind")

    def test_a_reader_in_the_middle_of_a_read_ends(self):
        browser = FakeBrowser(fast_close=False); self.addCleanup(browser.listener.close)
        parent, pid, said = self.under_a_parent(page_reader.command(False))
        self.say(parent, json.dumps({'page': 'A', 'browser': f'ws://127.0.0.1:{browser.port}/devtools'})); self.assertEqual(said.get(timeout=10), {'attached': True})
        browser.pages['A'].gate.clear()      # its answers to a read are held back
        self.say(parent, json.dumps({'read': 1, 'visits': [], 'loaded': False}))
        with self.assertRaises(queue.Empty): said.get(timeout=1)
        self.assert_gone([pid], self.killed(parent))


class AnInputThatIsCutShort(Killable):
    """A parent that is killed while it writes leaves half a line: it ends the process as the end of the input does."""
    def ends_after_half_a_line(self, command):
        child = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        self.addCleanup(child.wait); self.addCleanup(child.kill); self.addCleanup(child.stdout.close)
        child.stdin.write('{"cmd": "dr'); child.stdin.close()
        try: child.wait(GONE_WITHIN)
        except subprocess.TimeoutExpired: self.fail(f'still running {GONE_WITHIN} s after its input ended')

    def test_the_runtime_ends(self):
        self.ends_after_half_a_line([sys.executable, '-c', STUCK_IN_A_DRAIN, os.path.join(HERE, 'main.py'), str(self.folder / 'draining')])

    def test_a_reader_ends(self):
        browser = FakeBrowser(fast_close=False); self.addCleanup(browser.listener.close)
        self.ends_after_half_a_line(page_reader.command(False))


class TheWaits(unittest.TestCase):
    def test_a_runtime_and_then_its_children_are_gone_in_time(self):
        self.assertLess(main.END_WAIT + sweeper.CHILD_END_WAIT, GONE_WITHIN)


# ------------------------------------------------------------------------------------------------ the real runtime, its sweeper and its readers

def processes():
    """Each process's number, its parent's, the seconds of processor time it has had and its command."""
    out = subprocess.run(['ps', '-A', '-o', 'pid=,ppid=,time=,args='], capture_output=True, text=True, check=True).stdout
    for line in out.splitlines():
        pid, parent, spent, command = line.split(None, 3)
        seconds = 0.0
        for part in spent.replace('-', ':').split(':'): seconds = seconds * 60 + float(part)
        yield int(pid), int(parent), seconds, command


def children_of(pid, script):
    return [child for child, parent, _, command in processes() if parent == pid and script in command]


def processor_time(pid): return next((spent for found, _, spent, _ in processes() if found == pid), 0.0)


def large_tree(links=3000):
    """A page whose sweep outlasts GONE_WITHIN: the snapshot of `fixtures/a11-770/nav-buttons` with `links` links of its own. `seq` is past any the runtime's own reads have."""
    with open(os.path.join(HERE, 'fixtures', 'a11-770', 'nav-buttons', 'snapshot.json')) as f: fixture = json.load(f)
    root, link = fixture['nodes'][0], next(n for n in fixture['nodes'] if n['role'] == 'link')
    made = [dict(link, ix=i, uid=i, depth=1, indexInParent=i - 1, childrenIx=[], name=f'Link {i}', state={'focusable': True, 'linked': True}) for i in range(1, links + 1)]
    root = dict(root, childrenIx=list(range(1, links + 1)))
    return {**fixture, 'nodes': [root, *made], 'focusIx': 0, 'sel': None, 't': round(time.time() * 1000), 'page': 99, 'url': 'http://fixture.invalid/large', 'ms': 1, 'seq': 10 ** 6}


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class TheRuntimeAndItsProcesses(Killable):
    def started(self):
        browser = RunningBrowser(); self.addCleanup(browser.close)
        self.port = free_port()
        command = [str(PYTHON), '-I', os.path.join(HERE, 'main.py'), '--port', str(self.port), '--cdp', str(browser.port)]
        return self.under_a_parent(command, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS), 'TMPDIR': str(self.folder)})

    def ready(self):
        """A runtime that is up, with its sweeper and its readers: the parent, its number, theirs and its sweeper's."""
        parent, runtime, said = self.started()
        while said.get(timeout=60).get('type') != 'ready': pass
        readers = until(lambda: children_of(runtime, 'page_reader.py'), 30); [swept_by] = children_of(runtime, 'sweeper.py')
        self.pids += [swept_by, *readers]
        self.assertTrue(readers, 'no reader was started')
        return parent, runtime, swept_by

    def sweeping(self):
        """A runtime whose sweeper is in the middle of the sweep of a large page."""
        parent, runtime, swept_by = self.ready()
        self.wait_until_idle(swept_by)      # it has booted, and the sweeps of the browser's own pages are made
        before = processor_time(swept_by)
        urllib.request.urlopen(urllib.request.Request(f'http://127.0.0.1:{self.port}/snap', data=json.dumps(large_tree()).encode(), method='POST'), timeout=10).read()
        self.assertTrue(until(lambda: processor_time(swept_by) >= before + 2, 60), 'the sweep never began')
        return parent, runtime, swept_by

    def wait_until_idle(self, pid):
        def idle():
            before = processor_time(pid); time.sleep(3)
            return processor_time(pid) == before
        self.assertTrue(until(idle, 90), 'the sweeper never rested')

    def kill_and_check(self, parent, runtime):
        pids = [runtime, *children_of(runtime, 'sweeper.py'), *children_of(runtime, 'page_reader.py')]
        self.pids += pids
        self.assert_gone(pids, self.killed(parent))
        self.assertEqual(list(self.folder.glob('nvda-cfg-*')), [], "NVDA's configuration directory is left behind")

    def test_an_idle_runtime_ends(self):
        parent, runtime, swept_by = self.ready()
        self.wait_until_idle(swept_by)
        self.kill_and_check(parent, runtime)

    def test_a_booting_runtime_ends(self):
        parent, runtime, said = self.started()
        self.assertTrue(until(lambda: children_of(runtime, 'sweeper.py'), 30))
        self.assertTrue(said.empty(), 'the runtime was up already')
        self.kill_and_check(parent, runtime)

    def test_a_runtime_in_the_middle_of_a_sweep_ends(self):
        parent, runtime, _ = self.sweeping()
        self.kill_and_check(parent, runtime)

    def test_a_runtime_in_a_drain_with_a_sweep_out_ends(self):
        parent, runtime, _ = self.sweeping()
        self.say(parent, json.dumps({'cmd': 'drain', 'id': 1})); time.sleep(1)
        self.kill_and_check(parent, runtime)

    def test_a_runtime_that_is_killed_in_the_middle_of_a_sweep_leaves_no_process(self):
        parent, runtime, swept_by = self.sweeping()
        pids = [swept_by, *children_of(runtime, 'page_reader.py')]
        os.kill(runtime, signal.SIGKILL)
        self.assert_gone(pids, time.time())


if __name__ == '__main__': unittest.main()
