"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_elastic_pool.py'   (from the repository root)

A11-989: the pool of a replay asks the board between tasks and follows its lease. A stand-in for the board answers, and a clock moved by hand runs the tasks, so that no test sleeps or reaches the real `atomaut`."""
import concurrent.futures, contextlib, io, os, subprocess, sys, unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import elastic_pool as ep


class Time:
    """The clock, and an executor and a wait on it: a task takes the seconds its second part says, and ends when the clock is moved there. `fails` names tasks that raise."""
    def __init__(self, fails=()):
        self.now, self.ends, self.started, self.fails = 0.0, {}, {}, fails

    def clock(self): return self.now
    def sleep(self, seconds): self.now += seconds
    def __call__(self, max_workers): self.max_workers = max_workers; return self
    def __enter__(self): return self
    def __exit__(self, *raised): return False

    def submit(self, work, task):
        future = concurrent.futures.Future(); name, seconds = task
        self.started[name] = self.now; self.ends[future] = (self.now + seconds, work, task)
        assert len(self.ends) <= self.max_workers, 'more under way than the executor has threads for'
        return future

    def wait(self, futures, timeout=None, return_when=None):
        first = min(self.ends[f][0] for f in futures)
        if timeout is not None and self.now + timeout < first: self.now += timeout; return set(), set(futures)
        self.now = first; done = {f for f in futures if self.ends[f][0] == first}
        for future in done:
            _, work, task = self.ends.pop(future)
            if task[0] in self.fails: future.set_exception(RuntimeError(task[0]))
            else: future.set_result(work(task))
        return done, set(futures) - done


class Board:
    """Answers `answers(now)`, and keeps each ask as (when, running, most)."""
    def __init__(self, time, answers): self.time, self.answers, self.asks = time, answers, []
    def __call__(self, running, most, last):
        self.asks.append((self.time.now, running, most)); return self.answers(self.time.now)


class ThePool(unittest.TestCase):
    def run_pool(self, seconds, width=1, answers=lambda now: 4, board=True, fails=(), **more):
        time = Time(fails); board = Board(time, answers) if board else None; said = []
        tasks = [(f't{i}', s) for i, s in enumerate(seconds)]
        results, log = ep.run(tasks, lambda task: task[0].upper(), width, ask=board, say=said.append, clock=time.clock, wait=time.wait, sleep=time.sleep, executor=time, **more)
        return time, board, results, log, said

    def test_it_asks_before_the_first_start_naming_every_task(self):
        time, board, results, log, _ = self.run_pool([100, 100], width=11, afterwards=2)
        self.assertEqual(board.asks[0], (0, 0, 2))
        self.assertEqual(results, {('t0', 100): 'T0', ('t1', 100): 'T1'})

    def test_it_asks_after_an_end_with_the_jobs_falling_and_last_for_what_comes_after(self):
        _, board, _, log, _ = self.run_pool([100, 200, 300], afterwards=2)
        self.assertEqual(board.asks, [(0, 0, 3), (100, 2, 2), (200, 1, 1), (300, 0, 2)])
        self.assertEqual([(a['at'], a['running'], a['left'], a['answer']) for a in log['asks']][:2], [(0.0, 0, 3, 4), (100.0, 2, 2, 4)])
        self.assertEqual(log['meanUnderWay'], 2.0)

    def test_never_twice_in_five_seconds_and_an_end_inside_them_is_asked_about_late(self):
        _, board, _, _, _ = self.run_pool([100, 101, 102, 300], afterwards=2)
        self.assertEqual(board.asks, [(0, 0, 4), (100, 3, 3), (105, 1, 1), (300, 0, 2)])

    def test_the_last_ask_waits_out_the_five_seconds_too(self):
        time, board, _, _, _ = self.run_pool([100, 102], afterwards=2)
        self.assertEqual(board.asks[-2:], [(100, 1, 1), (105, 0, 2)])

    def test_while_tasks_wait_it_asks_every_minute_and_a_higher_answer_starts_more_above_the_width_it_started_with(self):
        time, board, _, _, _ = self.run_pool([200, 200, 200], width=1, answers=lambda now: 1 if now < 100 else 3)
        self.assertEqual([when for when, _, _ in board.asks[:3]], [0, 60, 120])
        self.assertEqual(time.started, {'t0': 0, 't1': 120, 't2': 120})

    def test_with_nothing_left_to_start_it_does_not_ask_by_the_minute(self):
        _, board, _, _, _ = self.run_pool([200, 300], answers=lambda now: 2)
        self.assertEqual([when for when, _, _ in board.asks], [0, 200, 300])

    def test_a_lower_answer_starts_nothing_new_and_stops_nothing(self):
        time, _, results, _, said = self.run_pool([100, 150, 10, 10], answers=lambda now: 2 if now < 100 else 1)
        self.assertEqual(time.started, {'t0': 0, 't1': 0, 't2': 150, 't3': 160})
        self.assertEqual(len(results), 4)
        self.assertEqual([line.split(' ', 2)[2] for line in said], ['0 under way, 4 left: 2 at a time', '1 under way, 3 left: 1 at a time'])

    def test_without_a_board_the_width_stays_and_nothing_is_asked_or_slept(self):
        time, _, results, log, _ = self.run_pool([100, 100, 100], width=2, board=False)
        self.assertEqual(time.started, {'t0': 0, 't1': 0, 't2': 100}); self.assertEqual((time.now, log['asks'], len(results)), (200, [], 3))

    def test_a_task_that_fails_ends_the_pool_and_nothing_more_is_started(self):
        time = Time(fails=('t0',))
        with self.assertRaisesRegex(RuntimeError, 't0'):
            ep.run([('t0', 10), ('t1', 20), ('t2', 30)], lambda task: task[0], 2, clock=time.clock, wait=time.wait, executor=time)
        self.assertEqual(set(time.started), {'t0', 't1'})


class TheAsk(unittest.TestCase):
    def test_the_command_and_its_arguments(self):
        with mock.patch.object(ep.subprocess, 'run', return_value=mock.Mock(stdout='9\n', stderr='budget: calm\n')) as ran, contextlib.redirect_stderr(io.StringIO()) as why:
            self.assertEqual(ep.share(2, 40, 1), 9)
            ep.share(0, 0, 1)
        self.assertEqual(why.getvalue(), 'budget: calm\nbudget: calm\n')      # both answers were another number than the last one
        self.assertEqual(ran.call_args_list[0], mock.call(['atomaut', 'budget', 'share', '--running=2', '--jobs=40'], capture_output=True, text=True, check=True, timeout=30))
        self.assertEqual(ran.call_args_list[1].args[0][-2:], ['--running=0', '--jobs=1'])

    def test_an_ask_that_fails_is_slow_or_cannot_be_read_keeps_the_last_number(self):
        for failure in (OSError(), subprocess.CalledProcessError(1, 'atomaut'), subprocess.TimeoutExpired('atomaut', 30)):
            with mock.patch.object(ep.subprocess, 'run', side_effect=failure), contextlib.redirect_stderr(io.StringIO()) as why: self.assertEqual(ep.share(1, 5, 7), 7)
            self.assertIn('could not be asked, so 7 stays', why.getvalue())
        with mock.patch.object(ep.subprocess, 'run', return_value=mock.Mock(stdout='not a number')), contextlib.redirect_stderr(io.StringIO()): self.assertEqual(ep.share(1, 5, 7), 7)

    def test_an_answer_that_changes_nothing_says_nothing(self):
        with mock.patch.object(ep.subprocess, 'run', return_value=mock.Mock(stdout='7', stderr='budget: calm')), contextlib.redirect_stderr(io.StringIO()) as why: ep.share(1, 5, 7)
        self.assertEqual(why.getvalue(), '')

    def test_the_board_is_asked_only_inside_a_lease_with_atomaut_there(self):
        with mock.patch.object(ep.shutil, 'which', lambda name, path=None: '/bin/atomaut'):
            self.assertIs(ep.board({'ATOMAUT_BUDGET_RUN': '1:replay-pass'}), ep.share); self.assertIs(ep.board({'ATOMAUT_BUDGET_JOBS': '2'}), ep.share)
            self.assertIsNone(ep.board({})); self.assertIsNone(ep.board({'AGENT_ORG_BUDGET_JOBS': '2'}))
        with mock.patch.object(ep.shutil, 'which', lambda name, path=None: None): self.assertIsNone(ep.board({'ATOMAUT_BUDGET_JOBS': '2'}))


if __name__ == '__main__': unittest.main()
