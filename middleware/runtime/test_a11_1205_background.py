"""A11-1205: AE_BACKGROUND=nice lowers the priority of the sweeper's process and of no other, and a run ends with the same records and counts with it as without it. The sweeper here is the real `sweeper.main` with
stand-ins for NVDA's side (as test_sweeper.py's), so that these run wherever the others do."""
import contextlib, io, os, pathlib, signal, subprocess, sys, tempfile, time, unittest
from unittest import mock

import background
import sweeper
from test_node_loss import tree
from test_sweeper import WithASweeper

HERE = os.path.dirname(os.path.abspath(__file__))
# `argv[1]`: a mark written when a sweep begins; `argv[2]`: the seconds it takes. What it finds is the links of the tree it was sent.
REAL_MAIN = r"""
import signal, sys, time, types
signal.signal(signal.SIGINT, signal.default_int_handler)
sys.path.insert(0, sys.argv[3])
sys.modules['predictor.nvda'] = types.SimpleNamespace(boot_nvda=lambda: None, SweepSession=None)
sys.modules['predictor.trees'] = types.SimpleNamespace(with_parts=None, without_elements=None, with_a_blank_last_line=None)
import sweeper
def sweep(snap, modules):
    open(sys.argv[1], 'w').close()
    time.sleep(float(sys.argv[2]))
    return {'lists': {'links': [n['name'] for n in snap['nodes'] if n['role'] == 'link']}, 'counts': {}, 'census': {}, 'keys': 0, 'errors': [], 'readThrough': {}, 'stops': {}, 'walks': {}, 'notDelivered': 0, 'ms': 7}
sweeper.sweep_snapshot = sweep
sweeper.main()
"""
# A runtime with one sweep out, for a run that is cancelled: SIGINT reaches its whole process group, as a Ctrl-C does.
RUNTIME = r"""
import signal, sys, time
signal.signal(signal.SIGINT, signal.default_int_handler)      # a suite started behind a `&` hands down an ignored SIGINT
sys.path.insert(0, sys.argv[1])
import sweeper
made = sweeper.Sweeper(command=[sys.executable, '-c', sys.argv[2], sys.argv[3], '60', sys.argv[1]])
print(made.child.pid, flush=True)
made.send(1, {'nodes': []})
time.sleep(60)
"""


def command(mark, seconds=0): return [sys.executable, '-c', REAL_MAIN, str(mark), str(seconds), HERE]


def waited_for(found, limit=10):
    deadline = time.time() + limit
    while not found() and time.time() < deadline: time.sleep(0.01)
    return found()


def switched(value): return mock.patch.dict(os.environ, {} if value is None else {background.VARIABLE: value})


def running(pid):
    """Whether the process is there and has not ended; one that ended and is not yet reaped has."""
    try:
        with open(f'/proc/{pid}/stat', encoding='utf-8') as f: return f.read().rsplit(')', 1)[1].split()[0] != 'Z'
    except OSError: return False


class TheSwitch(unittest.TestCase):
    def given(self, value):
        """What `give_way` added to the priority, and what it said."""
        said = io.StringIO()
        with mock.patch.object(os, 'nice') as nice, contextlib.redirect_stderr(said): background.give_way({} if value is None else {background.VARIABLE: value})
        return [call.args for call in nice.call_args_list], said.getvalue()

    def test_nice_lowers_the_priority_and_says_nothing(self):
        self.assertEqual(self.given('nice'), ([(10,)], ''))

    def test_unset_and_empty_change_nothing_and_say_nothing(self):
        self.assertEqual((self.given(None), self.given('')), (([], ''), ([], '')))

    def test_an_unknown_value_is_told_once_and_is_off(self):
        added, said = self.given('slots:2')
        self.assertEqual((added, said.count('\n')), ([], 1))
        self.assertIn("AE_BACKGROUND='slots:2' is not known", said)


class TheProcesses(WithASweeper):
    def setUp(self):
        super().setUp()
        environ = mock.patch.dict(os.environ); environ.start(); self.addCleanup(environ.stop)
        os.environ.pop(background.VARIABLE, None)      # a shell that has the switch set does not turn it on for the runs without
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup); self.folder = pathlib.Path(folder.name)

    def sweeping(self, value, seconds):
        """A predictor whose first sweep is being made, by a sweeper started under the switch `value`."""
        mark = self.folder / f'sweeping-{value}-{time.monotonic_ns()}'
        with switched(value): self.predictor_with(command(mark, seconds))
        self.two_states(); self.predictor.run_sweep()
        self.assertTrue(waited_for(mark.exists), 'the sweep never began')

    def test_the_sweeper_gives_way_and_the_runtime_does_not(self):
        own = os.getpriority(os.PRIO_PROCESS, 0)
        for value, added in ((None, 0), ('nice', background.NICE)):
            with self.subTest(value=value):
                self.sweeping(value, seconds=5)
                self.assertEqual(os.getpriority(os.PRIO_PROCESS, self.sweeper.child.pid), min(own + added, 19))
                self.assertEqual(os.getpriority(os.PRIO_PROCESS, 0), own)

    def ended(self, value, seconds, during):
        """The records and counts of a run in which `during` happens while a sweep is being made, and the sweeper after it."""
        self.sweeping(value, seconds)
        during()
        stats = self.finish()
        self.sweeper.close()
        records = [{k: v for k, v in record.items() if k != 't'} for record in self.records]      # `t`: when a failure was told
        return records, {name: stats[name] for name in ('failedSweeps', 'skippedSweeps', 'lostEvents', 'sweepMs')}, running(self.sweeper.child.pid)

    def test_a_page_closed_during_a_sweep_ends_the_same_with_the_switch_on(self):
        close = lambda: self.predictor.on_page_event({'e': 'closed', 'page': 1, 't': 3, 'url': 'http://x/b'})
        off, on = (self.ended(value, 0.5, close) for value in (None, 'nice'))
        self.assertEqual(on, off)
        self.assertEqual((off[1]['failedSweeps'], off[1]['sweepMs'], off[2]), (0, [7, 7], False))

    def test_a_sweeper_killed_during_a_sweep_ends_the_same_with_the_switch_on(self):
        off, on = (self.ended(value, 60, lambda: self.sweeper.child.kill()) for value in (None, 'nice'))
        self.assertEqual(on, off)
        self.assertEqual((off[1]['failedSweeps'], off[2]), (2, False))

    @unittest.skipUnless(os.path.isdir('/proc/self'), 'a process that ended is told from one that runs by /proc')
    def test_a_cancelled_run_leaves_no_process_with_the_switch_on(self):
        for value in (None, 'nice'):
            with self.subTest(value=value):
                mark = self.folder / f'cancelled-{value}'
                with switched(value):
                    runtime = subprocess.Popen([sys.executable, '-c', RUNTIME, HERE, REAL_MAIN, str(mark)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, start_new_session=True)
                self.addCleanup(runtime.stdout.close); self.addCleanup(runtime.wait); self.addCleanup(runtime.kill)
                child = int(runtime.stdout.readline())
                self.assertTrue(waited_for(mark.exists), 'the sweep never began')
                os.killpg(runtime.pid, signal.SIGINT)
                self.assertEqual(runtime.wait(10), -signal.SIGINT)
                self.assertTrue(waited_for(lambda: not running(child)), 'the sweeper is still there')


if __name__ == '__main__': unittest.main()
