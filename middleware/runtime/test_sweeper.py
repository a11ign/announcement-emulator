"""A11-598: the sweeps are made in a process of the runtime's own (sweeper.py), so that one does not hold up the reading of the trees. The runtime's side of it, with stand-ins for NVDA (test_node_loss.py) and for
the process, so that these run wherever the others do; test_main.py runs the real one."""
import json, os, pathlib, subprocess, sys, tempfile, threading, time, unittest
from unittest import mock

import main
import flags
from predictor.predictor import Predictor
import sweeper
from test_node_loss import StandInNvda, dialog_report, tree

# A sweeper that takes `argv[1]` seconds for each sweep and finds the links of the tree it was sent, and the keys that tree came with.
CHILD = r"""
import json, sys, time
for line in sys.stdin:
    asked = json.loads(line); time.sleep(float(sys.argv[1]))
    found = {'lists': {'links': [n['name'] for n in asked['snap']['nodes'] if n['role'] == 'link'], 'sent': sorted(asked['snap'])}, 'counts': {}, 'census': {}, 'keys': 0, 'errors': [], 'readThrough': {}, 'stops': {}, 'walks': {}, 'notDelivered': 0, 'ms': 7}
    print(json.dumps({'id': asked['id'], 'found': found}), flush=True)
"""


def stand_in(seconds=0): return [sys.executable, '-c', CHILD, str(seconds)]


# The real `sweeper.main`, with stand-ins for NVDA's side: what the boot registers for the process's end writes `argv[1]`, and a sweep presses keys for `argv[2]` seconds, taking whatever is raised in one for a
# key that failed, as q3/sweep.py's `Walker.perform` does.
REAL_MAIN = r"""
import atexit, sys, time, types
sys.path.insert(0, sys.argv[3])
def press(snap):
    open(sys.argv[1] + '.pressing', 'w').close()
    until = time.time() + float(sys.argv[2])
    while time.time() < until:
        try: time.sleep(0.01)
        except BaseException: pass
    return {'ms': 1}
def boot_nvda():
    atexit.register(lambda: open(sys.argv[1], 'w').close())
    open(sys.argv[1] + '.booted', 'w').close()
sys.modules['predictor.nvda'] = types.SimpleNamespace(boot_nvda=boot_nvda, SweepSession=None)      # all three before `sweeper` is imported, which reads them as it is
sys.modules['predictor.trees'] = types.SimpleNamespace(with_parts=None, without_elements=None, with_a_blank_last_line=None)
sys.modules['predictor.walks'] = types.SimpleNamespace(OUTSIDE_ROLES=None)
import sweeper
sweeper.sweep_snapshot = lambda snap, modules: press(snap)
sweeper.main()
"""


class WithASweeper(StandInNvda):
    def predictor_with(self, command):
        self.records = []; self.arrived = []
        self.sweeper = sweeper.Sweeper(self.arrived.append, command=command); self.addCleanup(self.close, self.sweeper)
        self.predictor = Predictor(self.records.append, sweep_with=self.sweeper)
        return self.predictor

    def close(self, made):
        made.child.kill(); made.close(); made.child.stdout.close()

    def see(self, snapshot, *reports):
        for report in reports: self.predictor.on_page_event(report)
        self.predictor.on_snapshot(snapshot)

    def two_states(self):
        """A load that is over, so that its sweep waits, and a route after it."""
        self.see(tree(1, dialog=False)); self.see(tree(2, url='http://x/b', link='History', dialog=False))

    def of_kind(self, kind): return [r for r in self.records if r['kind'] == kind]

    def finish(self, limit=10):
        """`finish`, in a thread: one that never returns fails the test and does not hang it."""
        stats = []
        finishing = threading.Thread(target=lambda: stats.append(self.predictor.finish()), daemon=True); finishing.start(); finishing.join(limit)
        self.assertFalse(finishing.is_alive(), 'finish() did not return')
        return stats[0]


class SweepingBesideTheRuntime(WithASweeper):
    def test_the_runtime_answers_while_a_sweep_runs(self):
        self.predictor_with(stand_in(seconds=3)); self.two_states()
        started = time.time(); self.assertTrue(self.predictor.run_sweep()); self.assertLess(time.time() - started, 0.2)
        started = time.time(); main.idle(self.predictor, False, {}, time.time()); self.assertLess(time.time() - started, 0.2)
        self.assertEqual(self.of_kind('sweep'), []); self.assertEqual(self.walks, [])      # nothing is walked in this process

    def test_one_sweep_is_out_at_a_time(self):
        self.predictor_with(stand_in(seconds=3)); self.two_states(); self.see(tree(3, dialog=False, link='Law school'))
        self.assertTrue(self.predictor.run_sweep()); self.assertFalse(self.predictor.run_sweep())
        self.assertEqual((len(self.predictor.sweeping), len(self.predictor.pending_sweeps)), (1, 1))

    def test_a_result_that_has_come_is_recorded_and_the_next_sweep_can_go(self):
        self.predictor_with(stand_in()); self.two_states(); self.see(tree(3, dialog=False, link='Law school'))
        self.predictor.run_sweep()
        deadline = time.time() + 5
        while not self.arrived and time.time() < deadline: time.sleep(0.01)
        self.predictor.collect_sweeps()
        self.assertEqual([r['lists']['links'] for r in self.of_kind('sweep')], [['Law']])
        self.assertTrue(self.predictor.run_sweep())

    def test_a_result_is_recorded_for_every_request_of_its_walk(self):
        self.predictor_with(stand_in(seconds=60)); self.see(tree(1), dialog_report(1)); self.see(tree(2))
        self.predictor.run_sweep()      # the dialog's
        self.predictor.settle_states(time.time() + 10)      # the load's state is over while the walk is out: it takes it
        self.assertEqual(self.of_kind('sweep'), [])
        self.predictor.on_swept({'id': 1, 'found': {'lists': {}, 'counts': {}, 'census': {}, 'keys': 0, 'errors': [], 'stops': {}, 'walks': {}, 'notDelivered': 0, 'ms': 9}})
        self.assertEqual([(r['trigger'], r['ms'], r['treeAt'], r['page'], r['url']) for r in self.of_kind('sweep')], [('dialog', 9, 1, 1, 'http://x/'), ('load', 0, 2, 1, 'http://x/')])
        self.assertEqual(self.predictor.stats['sweeps'], [9])

    def test_a_record_of_the_sweepers_has_the_fields_of_one_made_here_in_the_same_order(self):
        self.predictor_with(stand_in()); self.two_states(); self.finish()
        here = []
        predictor = Predictor(here.append); predictor.on_snapshot(tree(1, dialog=False)); predictor.on_snapshot(tree(2, url='http://x/b', link='History', dialog=False)); predictor.finish()
        self.assertEqual([list(r) for r in self.of_kind('sweep')], [list(r) for r in here if r['kind'] == 'sweep'])

    def test_what_index_children_added_to_a_tree_is_not_sent(self):
        self.predictor_with(stand_in()); self.see(tree(1, dialog=False)); self.finish()
        self.assertEqual(self.of_kind('sweep')[0]['lists']['sent'], sorted(tree(1)))

    def test_finish_waits_for_every_sweep_before_the_flags(self):
        self.predictor_with(stand_in(seconds=0.2)); self.two_states()
        swept_by_then = []
        def derive_flags(records, judged=()):
            swept_by_then.append(sum(r['kind'] == 'sweep' for r in records))
            return []
        with mock.patch.object(flags, 'derive_flags', derive_flags): stats = self.finish()
        self.assertEqual((swept_by_then, stats['sweepMs'], stats['failedSweeps']), ([2], [7, 7], 0))


class ASweeperThatIsGone(WithASweeper):
    def assert_two_lost(self, stats):
        self.assertEqual((stats['failedSweeps'], stats['sweepMs'], self.of_kind('sweep')), (2, [], []))
        self.assertEqual([r['where'] for r in self.of_kind('error')], ['sweeper'])
        self.assertIn('t', self.of_kind('error')[0])

    def test_a_sweeper_that_dies_fails_its_sweeps_and_finish_goes_on(self):
        self.predictor_with(stand_in(seconds=60)); self.two_states()
        self.predictor.run_sweep(); self.sweeper.child.kill()
        self.assert_two_lost(self.finish())

    def test_a_sweeper_that_was_dead_when_a_sweep_was_first_sent_is_told_the_same_way(self):
        self.predictor_with(stand_in()); self.sweeper.child.kill(); self.sweeper.child.wait(); self.two_states()
        self.assert_two_lost(self.finish())

    def test_a_sweeper_that_says_what_is_no_result_is_taken_for_gone(self):
        with mock.patch.object(threading, 'excepthook', lambda args: None):
            self.predictor_with([sys.executable, '-c', 'import sys, time; sys.stdin.readline(); print("not a result", flush=True); time.sleep(60)']); self.two_states()
            self.assert_two_lost(self.finish())

    def test_the_sweeps_scheduled_after_it_has_gone_are_counted_and_it_is_said_once(self):
        self.predictor_with(stand_in()); self.two_states()
        self.predictor.on_swept(sweeper.GONE)
        self.see(tree(3, url='http://x/c', link='Courses', dialog=False))
        stats = self.finish()
        self.assertEqual((stats['failedSweeps'], len(self.of_kind('error'))), (3, 1))

    def test_a_sweep_that_raises_is_answered_with_why_and_the_next_is_made(self):
        def sweep(snap):
            if snap['t'] == 1: raise KeyError('uid')
            return {'lists': {}, 'ms': 1}
        said = []
        sweeper.serve([json.dumps({'id': n, 'snap': {'t': n}}) for n in (1, 2)], said.append, sweep)
        self.assertEqual([json.loads(line) for line in said], [{'id': 1, 'error': "KeyError: 'uid'"}, {'id': 2, 'found': {'lists': {}, 'ms': 1}}])

    def test_a_sweep_that_failed_is_counted_and_told_and_the_next_can_go(self):
        self.predictor_with(stand_in(seconds=60)); self.two_states(); self.see(tree(3, url='http://x/c', dialog=False)); self.predictor.run_sweep()
        self.predictor.on_swept({'id': 1, 'error': "KeyError: 'uid'"})
        self.assertEqual((self.predictor.stats['failedSweeps'], [r['message'] for r in self.of_kind('error')]), (1, ["a sweep failed: KeyError: 'uid'"]))
        self.assertTrue(self.predictor.run_sweep())      # the sweeper is still there


class TheEndOfTheProcess(unittest.TestCase):
    """What NVDA registered for the end of the process is done however the process ends: a directory of its configuration is removed then, and those left behind once filled the agents host (A11-279)."""
    def setUp(self):
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup); self.ended = pathlib.Path(folder.name) / 'ended'

    def command(self, sweep_takes): return [sys.executable, '-c', REAL_MAIN, str(self.ended), str(sweep_takes), os.path.dirname(os.path.abspath(__file__))]

    def wait_for(self, mark):
        """Waits until the process has said `mark`: `booted`, when its end is registered and it takes SIGTERM; `pressing`, when a sweep is being made."""
        said = self.ended.with_name(f'ended.{mark}'); deadline = time.time() + 10
        while not said.exists() and time.time() < deadline: time.sleep(0.01)
        self.assertTrue(said.exists(), f'the process never said {mark}')

    def started(self, sweep_takes):
        made = sweeper.Sweeper(command=self.command(sweep_takes))
        self.addCleanup(made.child.stdout.close); self.addCleanup(made.child.kill)
        self.wait_for('booted')
        return made

    def test_when_the_runtime_says_no_more(self):
        made = self.started(sweep_takes=0); made.close()
        self.assertEqual((made.child.returncode, self.ended.exists()), (0, True))

    def test_when_the_runtime_quits_in_the_middle_of_a_sweep(self):
        made = self.started(sweep_takes=60); made.send(1, {}); self.wait_for('pressing')
        started = time.time(); made.close(timeout=0.3)
        self.assertEqual((made.child.returncode, self.ended.exists()), (0, True)); self.assertLess(time.time() - started, 5)

    def test_when_the_runtime_has_gone_before_the_result(self):
        child = subprocess.Popen(self.command(0), stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)      # not a `Sweeper`, whose thread reads it
        self.addCleanup(child.stdin.close); self.addCleanup(child.kill); self.wait_for('booted')
        child.stdout.close()      # no one is left to read the result
        child.stdin.write('{"id":1,"snap":{}}\n'); child.stdin.flush()
        self.assertEqual((child.wait(10), self.ended.exists()), (0, True))


class Closing(unittest.TestCase):
    def closed(self, code, timeout):
        made = sweeper.Sweeper(command=[sys.executable, '-c', code]); self.addCleanup(made.child.stdout.close)
        started = time.time(); made.close(timeout)
        return made.child.returncode, time.time() - started

    def test_a_sweeper_ends_when_its_input_does_and_is_waited_for(self):
        self.assertEqual(self.closed('import sys; sys.stdin.read()', timeout=10)[0], 0)

    def test_one_that_does_not_end_is_killed_after_the_wait(self):
        code, took = self.closed('import signal, time; signal.signal(signal.SIGTERM, signal.SIG_IGN); time.sleep(60)', timeout=0.3)
        self.assertNotEqual(code, 0); self.assertLess(took, 5)

    def test_it_is_gone_before_the_middleware_kills_the_runtime(self):
        self.assertLess(sweeper.QUIT_WAIT + sweeper.TERM_WAIT, 3)      # runtime.ts `stop`


if __name__ == '__main__': unittest.main()
