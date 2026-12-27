"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_replays_wait.py'   (from the repository root)

A11-1036: replays wait while a full pass or an exam is being read. The readings are stand-ins that hold the real lock of a made-up HOME with a reading's command line; no NVDA, no browser, no real `atomaut`."""
import contextlib, io, os, select, signal, subprocess, sys, time, unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import quiet_monitoring  # noqa: E402,F401
import reading_turn
import tidy_passes
from test_compare_replays import Host, write

HERE = os.path.dirname(os.path.abspath(__file__))
WAITING = 'waiting for a full pass or an exam to end'
ENDED = 'it has ended: going on'
LONG = 30      # seconds: more than any step here takes on a loaded host

# as production_exam.sh holds it: a process whose own first word is not the script's, the script named after it
EXAM = 'import fcntl, os, time\nf = open(os.environ["LOCK"], "a")\nfcntl.flock(f, fcntl.LOCK_EX)\nopen(os.environ["READY"], "w").close()\ntime.sleep(60)\n'


class Held(Host):
    def lock(self): return os.path.join(self.d, '.local', 'share', 'a11ign', 'dev-loop-reading.lock')

    def held(self, command, **env):
        ready = os.path.join(self.d, 'ready')
        os.makedirs(os.path.dirname(self.lock()), exist_ok=True)
        if os.path.exists(ready): os.remove(ready)
        holder = subprocess.Popen(command, start_new_session=True, env={**os.environ, **env})
        self.addCleanup(holder.wait); self.addCleanup(self.end, holder)
        self.until(lambda: os.path.exists(ready), 'the lock was not taken')
        return holder

    def reading(self, *args, name='dev_loop.sh', inherited=False):
        """`sh <name> <args>` holding slot 1. `inherited`: what it starts has the lock too, and outlives it."""
        script = write(os.path.join(self.d, 'held', name), f'exec 9>> "{self.lock()}"\nflock 9\nsleep 60 {"" if inherited else "9>&-"} &\ntouch "{os.path.join(self.d, "ready")}"\nwait\n')
        return self.held(['sh', script, *args])

    def exam(self):
        script = write(os.path.join(self.d, 'held', 'pass_scope.py'), EXAM)
        return self.held([sys.executable, script, 'run', '--', 'sh', 'agreement/production_exam.sh', 'in-scope'], LOCK=self.lock(), READY=os.path.join(self.d, 'ready'))

    def end(self, holder):
        try: os.killpg(holder.pid, signal.SIGKILL)
        except ProcessLookupError: pass
        holder.wait()

    def until(self, true, says):
        ends = time.monotonic() + LONG
        while not true():
            if time.monotonic() > ends: self.fail(says)
            time.sleep(0.02)

    def holds_the_pass(self, running): return os.path.realpath(self.pass_) in tidy_passes.process_at(f'/proc/{running.pid}').paths

    def current_is_the_pass(self):
        link = os.path.join(self.home, 'recordings', 'current')
        os.makedirs(os.path.dirname(link), exist_ok=True); os.symlink(self.pass_, link)
        return link

    def move(self, link):
        """As a `--full --record` pass does at its end."""
        os.remove(link); os.symlink(os.path.join(self.d, 'a-later-pass'), link)

    def line(self, pipe):
        if not select.select([pipe], [], [], LONG)[0]: self.fail('nothing was said')
        return pipe.readline()

    def finished(self, running):
        self.addCleanup(running.kill)
        out, err = running.communicate(timeout=LONG)
        self.assertEqual(running.returncode, 0, out + err)
        return out, err


class ANewReplay(Held):
    def waits_for(self, holder, command):
        running = self.start(); self.addCleanup(running.kill)
        said = self.line(running.stderr)
        self.assertIn(f'compare_replays: {WAITING}: ', said)
        self.assertIn(f'(PID {holder.pid}, ', said)
        self.assertIn(command, said)
        time.sleep(0.5)
        self.assertEqual((running.poll(), self.asks(), self.replays()), (None, [], []))
        self.assertTrue(self.holds_the_pass(running), 'the pass it waits for may tidy the recordings away')
        self.end(holder)      # SIGKILL: a reading that died
        out, err = self.finished(running)
        self.assertIn(f'compare_replays: {ENDED}', err)
        self.assertIn('budget run', self.asks())
        self.assertIn('2 same, 0 different, 0 failed', out)

    def test_it_waits_for_a_full_pass_names_it_and_goes_on_by_itself(self):
        self.waits_for(self.reading('out', '--full', 'why'), '--full why')

    def test_it_waits_for_an_exam_whose_script_is_not_the_first_word(self):
        self.waits_for(self.exam(), 'agreement/production_exam.sh in-scope')

    def test_it_replays_the_pass_that_was_current_as_it_started(self):
        holder = self.reading('out', '--full', 'why'); link = self.current_is_the_pass()
        running = subprocess.Popen([sys.executable, os.path.join(HERE, 'compare_replays.py'), self.base, self.other, '--whole', 'why'], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=self.environ())
        self.addCleanup(running.kill)
        self.assertIn(WAITING, self.line(running.stderr))
        self.move(link); self.end(holder)
        self.assertIn('2 same, 0 different, 0 failed', self.finished(running)[0])

    def goes_on(self):
        out, err = self.finished(self.start())
        self.assertNotIn(WAITING, err); self.assertNotIn(ENDED, err)
        self.assertIn('2 same, 0 different, 0 failed', out)

    def test_an_only_reading_holds_nothing_up(self):
        self.reading('out', '--only', '18001')
        self.goes_on()

    def test_neither_does_a_holder_that_is_neither_a_pass_nor_an_exam(self):
        self.reading('--full', name='unexplained_split.sh')
        self.goes_on()

    def test_nor_what_inherited_the_lock_of_a_full_pass_that_died(self):
        holder = self.reading('out', '--full', 'why', inherited=True)
        os.kill(holder.pid, signal.SIGKILL); holder.wait()      # its `sleep` lives on, with the lock
        self.assertNotEqual(subprocess.run(['flock', '-n', self.lock(), 'true']).returncode, 0)
        self.goes_on()

    def replay_pass(self, *args, atomaut=None):
        # written before the script starts: one rewritten while it runs can be "Text file busy"
        write(os.path.join(self.d, 'bin', 'atomaut'), atomaut or f'#!/bin/sh\necho "$*" >> "{self.asked}"\n')
        running = subprocess.Popen(['sh', os.path.join(HERE, 'replay_pass.sh'), os.path.join(self.d, 'out'), '--only', '18001', *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=self.environ())
        self.addCleanup(running.kill)
        return running

    def test_replay_pass_sh_waits_before_it_asks_for_a_lease_for_the_recordings_current_as_it_started(self):
        holder = self.reading('out', '--full', 'why'); link = self.current_is_the_pass()
        running = self.replay_pass()
        self.assertIn(f'replay_pass.sh: {WAITING}', self.line(running.stderr))
        time.sleep(0.5)
        self.assertEqual((running.poll(), self.asks()), (None, []))
        self.assertTrue(self.holds_the_pass(running))
        self.move(link); self.end(holder)
        self.assertIn(f'replay_pass.sh: {ENDED}', self.finished(running)[1])
        [asked] = self.asks()
        self.assertTrue(asked.startswith('budget run ') and asked.endswith(f'--recordings {os.path.realpath(self.pass_)}'), asked)

    def test_recordings_that_are_not_there_are_refused_without_waiting(self):
        self.reading('out', '--full', 'why')
        runs_it = '#!/bin/sh\nshift 2; while [ "$1" != -- ]; do shift; done; shift; exec "$@"\n'
        running = self.replay_pass('--recordings', os.path.join(self.d, 'mistyped'), atomaut=runs_it)
        _, err = running.communicate(timeout=LONG)
        self.assertEqual(running.returncode, 2, err)
        self.assertIn('no recordings at', err)
        self.assertNotIn(WAITING, err)

    def test_a_kill_of_replay_pass_sh_ends_its_wait(self):
        self.reading('out', '--full', 'why'); self.current_is_the_pass()
        running = self.replay_pass()
        self.line(running.stderr)
        running.kill(); running.wait()
        self.assertTrue(select.select([running.stderr], [], [], LONG)[0], 'the wait lives on')
        self.assertEqual(running.stderr.read(), '')      # the end of the pipe: nothing holds it


class WhatTheWaitSays(unittest.TestCase):
    def test_the_holder_is_named_again_only_when_it_is_another(self):
        looks = iter([(1, 'the first build'), (1, 'the first build, a minute on'), (2, 'the second build'), None])
        with mock.patch.object(reading_turn, 'read_alone', lambda: next(looks)), mock.patch.object(reading_turn.time, 'sleep'), contextlib.redirect_stderr(io.StringIO()) as said:
            reading_turn.wait_while_alone('who')
        self.assertEqual(said.getvalue().splitlines(), [f'who: {WAITING}: the first build', f'who: {WAITING}: the second build', f'who: {ENDED}'])


class AReplayUnderWay(Held):
    def test_it_keeps_what_is_under_way_starts_no_other_until_the_pass_ends_and_then_finishes(self):
        self.behave(self.base, sleep=2); self.behave(self.other, sleep=2)
        env = self.environ(ATOMAUT_BUDGET_JOBS='1', PATH='/usr/bin:/bin')      # one place, and no board to ask
        running = subprocess.Popen([sys.executable, os.path.join(HERE, 'compare_replays.py'), self.base, self.other, '--recordings', 'pass-1'], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env)
        self.addCleanup(running.kill)
        self.until(lambda: os.path.exists(self.log), 'no replay began')
        holder = self.reading('out', '--full', 'why')
        answers = lambda: [name for name in os.listdir(self.store) if name.endswith('.answer')]
        self.until(lambda: answers(), 'the replay under way was not kept')
        time.sleep(1)
        self.assertEqual((running.poll(), len(self.replays()), len(answers())), (None, 1, 1))
        self.assertTrue(self.holds_the_pass(running))
        self.end(holder)
        out, _ = self.finished(running)
        self.assertEqual(len(self.replays()), 1)
        self.assertIn('nothing more is started until a full pass or an exam ends: ', out)
        self.assertIn('2 same, 0 different, 0 failed', out)


if __name__ == '__main__': unittest.main()
