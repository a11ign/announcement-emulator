"""systemd-run --user --scope --collect python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_reading_turn.py'   (from the repository root)

A11-947: a reading waits for its turn before it asks for a lease. The lock's holders are real processes in a temporary `HOME`; `atomaut` is a stand-in that says what it was asked. No test asks the host's board."""
import fcntl, glob, json, os, re, shutil, signal, subprocess, sys, tempfile, time, unittest
from unittest import mock

import quiet_monitoring  # noqa: F401
from without_host_records import setUpModule, tearDownModule      # noqa: E402,F401  (unittest calls them)
from test_dev_loop import kernel_says, path_without_atomaut, write_fake
from test_dev_loop_ends import Loop
from test_pass_scope import ENDINGS, HERE, IN_A_SCOPE, alive, lines, read

import next_batch
import reading_turn

SCRIPT = os.path.join(HERE, 'dev_loop.sh')
EXAM, SPLIT = os.path.join(HERE, 'production_exam.sh'), os.path.join(HERE, 'unexplained_split.sh')
TURN = os.path.join(HERE, 'reading_turn.py')
# holds the lock, or (`wait`) opens it before the holder does and then waits for it: an older process that has no lock
HOLDS = """import fcntl, sys, time
f = open(sys.argv[1], 'a')
if sys.argv[2] == 'wait':
    print('open', flush=True); sys.stdin.readline()
    fcntl.flock(f, fcntl.LOCK_EX)
else:
    fcntl.flock(f, fcntl.LOCK_EX)
    if sys.argv[2] == 'written':      # as a reading of this code does: its PID in the file
        import os; f.truncate(0); print(os.getpid(), os.environ.get('SHARDS_HELD', '3'), file=f, flush=True)
    print('held', flush=True); time.sleep(300)
"""


class Holders(unittest.TestCase):
    """The fixtures: a temporary HOME, a stand-in `atomaut` and processes that hold locks."""
    def setUp(self):
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup)
        self.home = os.path.realpath(folder.name)
        self.lock = os.path.join(self.home, '.local/share/a11ign/dev-loop-reading.lock'); os.makedirs(os.path.dirname(self.lock))
        self.bin, self.leases = os.path.join(self.home, 'bin'), os.path.join(self.home, 'leases'); os.makedirs(self.bin)
        self.atomaut()
        self.shared_server()
        self.meminfo = os.path.join(self.home, 'meminfo'); self.free_memory(64)      # not the host's, which would lower what is asked for

    def free_memory(self, gib):
        with open(self.meminfo, 'w') as f: f.write(f'MemTotal: {gib * 1024 ** 2} kB\nMemAvailable: {gib * 1024 ** 2} kB\n')

    def shared_server(self, state='active'):
        """The shared page server as frozen_pages.sh's `serving` sees it, for this HOME: without it a reading runs alone."""
        write_fake(self.bin, 'systemctl', f'echo {state}')
        env = os.path.join(self.home, '.config', 'a11ign', 'announcement-emulator-frozen-pages.env'); os.makedirs(os.path.dirname(env), exist_ok=True)
        with open(env, 'w') as f: f.write(f'FROZEN_HOME={os.path.join(self.home, ".local/share/a11ign/frozen-pages")}\n')

    def atomaut(self, then='exit 0'): write_fake(self.bin, 'atomaut', f'echo "$@" >> "{self.leases}"\n{then}')

    def asked(self): return read(self.leases).splitlines() if os.path.exists(self.leases) else []

    def env(self, **more):
        clean = {k: v for k, v in os.environ.items() if k not in (*reading_turn.IN_A_LEASE, reading_turn.STARTED, reading_turn.PLACE, 'SHARDS', 'WORKERS', 'ATOMAUT_TICKET')}
        return {**clean, 'HOME': self.home, 'DEV_LOOP_HOME': os.path.join(self.home, 'loop'), 'MEMINFO': self.meminfo, 'PATH': f'{self.bin}:{path_without_atomaut()}', **more}

    def holding(self, ticket='A11-941', how='hold', lock=None, shards=3):
        env = self.env(SHARDS_HELD=str(shards), **({'ATOMAUT_TICKET': ticket} if ticket else {}))
        os.makedirs(os.path.dirname(lock or self.lock), exist_ok=True)
        process = subprocess.Popen([sys.executable, '-c', HOLDS, lock or self.lock, how], stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=env, text=True)
        self.addCleanup(process.communicate); self.addCleanup(process.kill)
        self.assertTrue(process.stdout.readline())
        return process

    def release(self, holder): holder.kill(); holder.wait()

    def second(self): return reading_turn.second_of(self.lock)

    def full(self, *args, **env): return ['sh', SCRIPT, os.path.join(self.home, 'out'), '--full', 'a test', *args], self.env(**env)

    def only(self, *args, **env): return ['sh', SCRIPT, os.path.join(self.home, 'out'), '--only', '18527', *args], self.env(**env)

    def run_it(self, started):
        argv, env = started
        return subprocess.run(argv, env=env, capture_output=True, text=True, timeout=60, cwd=self.home)

    def start_it(self, started):
        argv, env = started
        output = open(os.path.join(self.home, 'output'), 'w'); self.addCleanup(output.close)
        process = subprocess.Popen(argv, env=env, stdout=output, stderr=output, cwd=self.home)
        self.addCleanup(process.wait); self.addCleanup(process.kill)
        return process

    def output(self): return read(os.path.join(self.home, 'output'))

    def wait_for(self, holds, what):
        end = time.monotonic() + 30
        while not holds():
            if time.monotonic() > end: self.fail(f'no {what}:\n{self.output()}')
            time.sleep(0.05)


class Turn(Holders):
    def test_a_run_that_waits_names_whose_reading_it_waits_for_and_asks_for_no_lease(self):
        holder = self.holding()
        done = self.run_it(self.only('--wait', '2'))
        self.assertEqual((done.returncode, self.asked()), (75, []), done.stderr)
        self.assertIn(f"waiting for its turn, at most 2 s: A11-941's reading (PID {holder.pid}, ", done.stderr)
        self.assertIn('0 min)', done.stderr)

    def test_one_lease_is_asked_for_and_only_once_the_lock_is_let_go(self):
        holder = self.holding()
        waiting = self.start_it(self.only('--wait', '60'))
        self.wait_for(lambda: 'waiting for its turn' in self.output(), 'wait')
        self.assertEqual(self.asked(), [])
        self.release(holder)
        self.assertEqual(waiting.wait(30), 0, self.output())
        self.assertEqual(self.asked(), [f'budget run --name=foresay-reading --jobs=9 --min-jobs=3 --memory=8526M -- sh {SCRIPT} {self.home}/out --only 18527 --wait 60'])

    def test_with_no_wait_a_held_lock_is_refused_at_once_with_the_holder_named(self):
        self.holding(ticket='')
        done = self.run_it(self.only())
        self.assertEqual((done.returncode, self.asked()), (2, []), done.stderr)
        self.assertIn('another reading is running: a reading of no ticket (PID ', done.stderr)

    def test_inside_a_lease_nothing_is_waited_for(self):
        self.holding()
        for name in reading_turn.IN_A_LEASE:
            with self.subTest(name):
                began = time.monotonic()
                done = self.run_it(self.only('--wait', '600', **{name: '8'}))
                self.assertLess(time.monotonic() - began, 20)
                self.assertEqual((done.returncode, self.asked()), (2, []), done.stderr)
                self.assertIn("A11-941's reading", done.stderr)
                self.assertIn('run dev_loop.sh outside it, with `--wait <seconds>`', done.stderr)

    def turn(self, *command, wait='0', pages=None, **env):
        counted = ['--pages', str(pages)] if pages else []
        return [sys.executable, TURN, 'start', self.lock, '--home', os.path.join(self.home, 'loop'), '--wait', wait, '--min-copies', '4', '--copy-mib', '2304', '--copy-uses-mib', '1037', '--copy-cores-percent', '120', *counted, '--', *command], self.env(**env)

    def sizes(self, started):
        """The jobs and memory of the one lease that the run `started` asks for."""
        if os.path.exists(self.leases): os.remove(self.leases)
        done = self.run_it(started)
        self.assertEqual((done.returncode, len(self.asked())), (0, 1), done.stderr)
        return re.search(r'--jobs=(\d+) .*--memory=(\d+M) --', self.asked()[0]).groups()

    def test_the_cores_and_the_memory_of_each_copy_are_asked_for_and_there_are_no_more_copies_than_pages(self):
        for pages, env, asked in ((2, {}, ('3', '3341M')), (3, {}, ('4', '4378M')), (20, {}, ('10', '9563M')), (7, {}, ('9', '8526M')), (20, {'WORKERS': '3'}, ('4', '4378M')), (20, {'WORKERS': '12'}, ('10', '9563M')), (2, {'SHARDS': '6'}, ('3', '3341M'))):
            with self.subTest(pages=pages, env=env):
                self.assertEqual(self.sizes(self.turn('true', pages=pages, **env)), asked)

    def test_shards_above_8_ask_by_the_same_rule_and_for_no_more_than_16(self):
        for pages, shards, asked in ((48, '12', ('15', '13711M')), (48, '9', ('11', '10600M')), (48, '16', ('20', '17859M')), (48, '40', ('20', '17859M')), (7, '12', ('9', '8526M'))):
            with self.subTest(pages=pages, shards=shards):
                self.assertEqual(self.sizes(self.turn('true', pages=pages, SHARDS=shards)), asked)

    def test_more_than_8_copies_wait_to_be_alone_and_those_the_pages_leave_under_9_do_not(self):
        self.holding(how='written', shards=2)      # another reading would start beside this one
        done = self.run_it(self.turn('true', pages=48, SHARDS='12'))
        self.assertEqual((done.returncode, self.asked()), (2, []), done.stderr)
        done = self.run_it(self.turn('true', pages=7, SHARDS='12'))
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn('--jobs=5 --min-jobs=5 --memory=5415M --', self.asked()[0])      # the 4 shards the other leaves

    def test_with_no_budget_tool_shards_above_8_read_beside_another_as_before(self):
        os.remove(os.path.join(self.bin, 'atomaut'))
        self.holding(how='written', shards=2)
        done = self.run_it(self.turn('sh', '-c', 'echo read', pages=48, SHARDS='12'))
        self.assertEqual((done.returncode, done.stdout), (0, 'read\n'), done.stderr)

    def test_a_reading_of_a_few_pages_asks_for_a_copy_to_each_of_them_and_of_the_guard_pages(self):
        six_guards = '18113'      # one of the six guard pages: asked for, it is still read once
        for selector, asked in ((six_guards, ('8', '7489M')), ('18527', ('9', '8526M')), ('18527,18521,18522', ('10', '9563M')), ('worst:3', ('10', '9563M'))):      # worst: with no pass to choose from: the run refuses, and the lease does not guess low
            with self.subTest(selector):
                argv, env = self.only()
                argv[argv.index('--only') + 1] = selector
                self.assertEqual(self.sizes((argv, env)), asked)
        self.assertEqual(self.sizes(self.full()), ('10', '9563M'))

    def test_no_cores_are_asked_for_copies_that_the_free_memory_will_not_hold(self):
        """A11-1090: a lease of 10 cores for 8 copies, of which the pass's MemoryHigh then allowed 5, which used 6.55."""
        for gib, env, asked in ((21, {'SHARDS': '12'}, ('14', '12674M')), (22, {'SHARDS': '12'}, ('15', '13711M')), (17, {}, ('9', '8526M')), (15, {}, ('6', '6452M')), (9, {}, ('2', '2304M')),
                                (21, {'SHARDS': '1'}, ('6', '11520M')), (21, {'SHARDS': '0'}, ('6', '11520M'))):      # the batch path's workers share one limit: COPY_MIB each
            with self.subTest(gib=gib, env=env):
                self.free_memory(gib)
                self.assertEqual(self.sizes(self.turn('true', pages=48, **env)), asked)
        self.free_memory(15)
        self.assertIn('holds 5 of 8 copies', self.run_it(self.turn('true', pages=48)).stderr)
        self.assertEqual(self.sizes(self.turn('true', pages=48, DEV_LOOP_COPIES='12')), ('15', '13312M'))      # never lowered

    def told(self, *, pages=48, **env):
        """$DEV_LOOP_LOWERED as the command finds it, or None where it has none."""
        self.atomaut('while [ "$1" != -- ]; do shift; done; shift\nexec "$@"')
        done = self.run_it(self.turn('sh', '-c', 'echo "${DEV_LOOP_LOWERED-none}"', pages=pages, **env))
        self.assertEqual(done.returncode, 0, done.stderr)
        return None if done.stdout == 'none\n' else done.stdout.strip()

    def test_the_command_is_told_what_lowered_the_copies_before_the_lease_was_asked_for(self):
        """A11-1109: it sees a small lease alone, and would blame its cores."""
        free = 'the memory free beside what the host keeps holds'
        self.assertIsNone(self.told(DEV_LOOP_LOWERED='3 lowered to what an earlier start said'))
        self.assertEqual(self.told(pages=7), '7 lowered to the 7 pages to read')
        self.free_memory(15)
        self.assertEqual(self.told(SHARDS='12'), f'5 lowered to the 5 copies {free}')
        self.assertEqual(self.told(pages=7), f'5 lowered to the 7 pages to read, lowered to the 5 copies {free}')
        self.free_memory(40)
        self.holding(how='written', shards=2)
        self.assertEqual(self.told(), '4 lowered to the 4 shards the other reading leaves')

    def test_with_dev_loop_copies_the_lease_asks_for_the_cores_of_each_copy_and_for_what_the_measured_pages_held(self):
        for copies, pages, asked in (('8', 24, ('10', '9421M')), ('9', 24, ('11', '13312M')), ('12', 24, ('15', '13312M')), ('16', 24, ('20', '17101M')), ('16', 7, ('9', '17101M')), ('12', None, ('15', '13312M'))):
            with self.subTest(copies=copies, pages=pages):
                self.assertEqual(self.sizes(self.turn('true', pages=pages, DEV_LOOP_COPIES=copies)), asked)

    def test_a_reading_inside_the_turn_its_caller_holds_leases_all_it_asks_for_and_waits_for_nothing(self):
        for lock in (self.lock, self.second()):
            f = open(lock, 'a'); self.addCleanup(f.close)
            fcntl.flock(f, fcntl.LOCK_EX)
        self.assertEqual(self.sizes(self.only(DEV_LOOP_COPIES='12', DEV_LOOP_TURN_HELD=str(os.getpid()))), ('9', '13312M'))

    def test_a_reading_with_dev_loop_copies_waits_to_be_alone(self):
        self.holding(how='written', shards=2)      # another reading would start beside this one
        done = self.run_it(self.only(DEV_LOOP_COPIES='8'))
        self.assertEqual((done.returncode, self.asked()), (2, []), done.stderr)

    def test_the_memory_of_a_copy_is_the_one_budget_sh_names(self):
        """A tree of this one with another figure in budget.sh."""
        middleware = os.path.join(self.home, 'tree', 'middleware'); agreement = os.path.join(middleware, 'agreement')
        shutil.copytree(HERE, agreement, ignore=shutil.ignore_patterns('__pycache__', 'fixtures'))
        budget = os.path.join(agreement, 'budget.sh'); text = read(budget)
        self.assertEqual(text.count('\nCOPY_MIB=2304\n'), 1)
        with open(budget, 'w') as f: f.write(text.replace('\nCOPY_MIB=2304\n', '\nCOPY_MIB=2000\n'))
        argv, env = self.full()
        argv[1] = os.path.join(agreement, 'dev_loop.sh')
        self.assertEqual(self.sizes((argv, env)), ('10', '9259M'))
        with open(budget, 'w') as f: f.write(text.replace('\nCOPY_USES_MIB=1037\n', '\nCOPY_USES_MIB=1000\n'))
        self.assertEqual(self.sizes((argv, env)), ('10', '9304M'))

    def test_inside_a_lease_a_free_turn_is_read_in_that_lease_and_no_second_one_is_asked_for(self):
        done = self.run_it(self.turn('sh', '-c', 'echo read', ATOMAUT_BUDGET_RUN='1:mine'))
        self.assertEqual((done.returncode, done.stdout, self.asked()), (0, 'read\n', []), done.stderr)

    def test_a_free_turn_with_no_lease_to_ask_for_starts_the_reading_once_and_never_itself_again(self):
        asked = os.path.join(self.home, 'asked')
        write_fake(self.bin, 'systemd-run', f'echo started >> "{asked}"')
        for without_atomaut, env in ((False, {'ATOMAUT_BUDGET_RUN': '1:mine'}), (True, {})):
            with self.subTest(without_atomaut=without_atomaut):
                if os.path.exists(asked): os.remove(asked)
                if without_atomaut: os.remove(os.path.join(self.bin, 'atomaut'))
                argv, environment = self.full(**env)
                done = self.run_it((argv, {**kernel_says(self.home, high='max'), **environment, 'PATH': environment['PATH']}))
                self.assertEqual((done.returncode, self.asked()), (0, []), done.stderr)
                self.assertGreater(len(read(asked).splitlines()), 0)

    def test_without_atomaut_the_wait_is_the_same_and_the_reading_has_no_lease(self):
        os.remove(os.path.join(self.bin, 'atomaut'))
        holder = self.holding()
        waiting = self.start_it(self.turn('sh', '-c', 'echo read', wait='60'))
        self.wait_for(lambda: 'waiting for its turn' in self.output(), 'wait')
        self.release(holder)
        self.assertEqual(waiting.wait(30), 0, self.output())
        self.assertIn('read\n', self.output())

    def test_a_turn_lost_between_the_wait_and_the_lease_is_waited_for_again_and_the_caller_never_sees_it(self):
        once = os.path.join(self.home, 'once')
        self.atomaut(f'[ -f "{once}" ] || {{ touch "{once}"; exit 76; }}\nexit 0')
        done = self.run_it(self.only('--wait', '60'))
        self.assertEqual((done.returncode, len(self.asked())), (0, 2), done.stderr)
        self.assertIn('the lease is given back', done.stderr)

    def test_every_other_status_is_handed_on_after_one_lease(self):
        for status in (1, 3, 75):
            with self.subTest(status):
                if os.path.exists(self.leases): os.remove(self.leases)
                self.atomaut(f'exit {status}')
                done = self.run_it(self.only('--wait', '5'))
                self.assertEqual((done.returncode, len(self.asked())), (status, 1), done.stderr)

    def test_the_run_under_the_lease_that_finds_the_turn_taken_ends_so_that_it_is_waited_for_again(self):
        self.holding()
        for started, status in ((reading_turn.WAITS, 76), (reading_turn.ONCE, 2), ('', 2)):
            env = {**kernel_says(self.home), reading_turn.STARTED: started, 'FROZEN_BIND': ''}
            done = subprocess.run(['sh', SCRIPT, '--in-scope', os.path.join(self.home, 'out'), '--pass', '1', '--no-build', '--primary-only', '--full', 'a test'], env=env, capture_output=True, text=True, timeout=60)
            self.assertEqual(done.returncode, status, done.stderr)
        self.assertIn("another reading is running: A11-941's reading", done.stderr)

    def test_the_cores_asked_for_follow_workers_and_shards_and_the_fewest_never_pass_them(self):
        for started, env, cores, fewest, copies in ((self.full, {}, 10, 5, 8), (self.only, {}, 9, 3, 7), (self.full, {'WORKERS': '3'}, 4, 4, 3), (self.only, {'SHARDS': '6'}, 8, 3, 6), (self.only, {'SHARDS': '1'}, 9, 3, 7),
                                                    (self.only, {'SHARDS': '12'}, 9, 3, 7), (self.only, {'SHARDS': '8', 'WORKERS': '2'}, 9, 3, 7), (self.only, {'SHARDS': '1', 'WORKERS': '2'}, 3, 3, 2), (self.only, {'SHARDS': '1', 'WORKERS': '1'}, 2, 2, 1)):
            with self.subTest(env=env, fewest=fewest):
                if os.path.exists(self.leases): os.remove(self.leases)
                self.assertEqual(self.run_it(started(**env)).returncode, 0)
                shared = env.get('SHARDS') == '1'      # the batch path
                self.assertIn(f'--jobs={cores} --min-jobs={fewest} --memory={copies * 2304 if shared else copies * 1037 + 1267}M --', self.asked()[0])

    def test_a_wait_that_is_not_seconds_or_is_for_a_pass_that_only_scores_is_refused(self):
        for args, words in ((('--only', '1', '--wait', 'soon'), 'whole seconds'), (('--score-only', self.home, 'devtools-macos', '--wait', '5'), 'takes no turn')):
            done = self.run_it((['sh', SCRIPT, os.path.join(self.home, 'out'), *args], self.env()))
            self.assertEqual((done.returncode, self.asked()), (2, []), done.stderr)
            self.assertIn(words, done.stderr)

    def test_a_process_that_only_waits_for_the_lock_is_not_called_its_holder(self):
        waiter = self.holding(ticket='A11-940', how='wait')
        holder = self.holding()
        waiter.stdin.write('go\n'); waiter.stdin.flush()
        self.wait_for_blocked(waiter.pid)
        self.assertEqual(reading_turn.holder(self.lock)[0], holder.pid)

    def wait_for_blocked(self, pid):
        end = time.monotonic() + 30
        while not any('->' in line and str(pid) in line.split() for line in read('/proc/locks').splitlines()):
            self.assertLess(time.monotonic(), end, 'the waiter never waited')
            time.sleep(0.05)

    def test_a_holder_that_cannot_be_seen_is_unknown(self):
        open(self.lock, 'a').close()
        self.assertEqual(reading_turn.holder(self.lock), (None, reading_turn.UNKNOWN))
        self.assertEqual(reading_turn.holder(os.path.join(self.home, 'absent')), (None, reading_turn.UNKNOWN))

    def test_the_holder_of_a_lock_taken_through_a_descriptor_is_the_shell_that_has_it(self):
        """`flock -n 9` takes the lock through a child that has ended, as the run does."""
        shell = subprocess.Popen(['sh', '-c', f'exec 9> "{self.lock}"; flock -n 9; echo held; read line'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env=self.env())
        self.addCleanup(shell.communicate); self.addCleanup(shell.kill)
        self.assertEqual(shell.stdout.readline(), 'held\n')
        self.assertEqual(reading_turn.holder(self.lock)[0], shell.pid)

    def test_a_hangup_reaches_the_reading_so_that_its_traps_run(self):
        ready, trapped = os.path.join(self.home, 'ready'), os.path.join(self.home, 'trapped')
        self.atomaut('while [ "$1" != -- ]; do shift; done; shift\nexec "$@"')
        running = self.start_it(self.turn('sh', '-c', f'trap \'echo yes > "{trapped}"; exit 0\' HUP; touch "{ready}"; while :; do sleep 0.1; done'))
        self.wait_for(lambda: os.path.exists(ready), 'reading')
        running.send_signal(signal.SIGHUP)
        self.assertEqual(running.wait(30), 128 + signal.SIGHUP, self.output())
        self.assertEqual(read(trapped), 'yes\n')

    def test_a_script_that_is_killed_while_it_waits_leaves_nothing(self):
        self.holding()
        for sig, status in ((signal.SIGTERM, -signal.SIGTERM), (signal.SIGKILL, -signal.SIGKILL)):
            waiting = self.start_it(self.only('--wait', '600'))
            self.wait_for(lambda: 'waiting for its turn' in self.output(), 'wait')
            self.assertEqual(read(f'/proc/{waiting.pid}/task/{waiting.pid}/children').split(), [])
            waiting.send_signal(sig)
            self.assertEqual(waiting.wait(30), status, self.output())
            self.assertEqual(self.asked(), [])

    def test_a_script_that_is_killed_while_the_board_has_not_given_the_lease_yet_leaves_nothing(self):
        queued = os.path.join(self.home, 'queued')
        self.atomaut(f'echo $$ > "{queued}"; exec sleep 300')
        for sig, status in ((signal.SIGTERM, 128 + signal.SIGTERM), (signal.SIGKILL, -signal.SIGKILL)):
            with self.subTest(sig.name):
                if os.path.exists(queued): os.remove(queued)
                waiting = self.start_it(self.only())
                self.wait_for(lambda: lines(queued), 'ask for a lease')
                waiting.send_signal(sig)
                self.assertEqual(waiting.wait(30), status, self.output())
                self.wait_for(lambda: not alive(int(lines(queued)[0])), 'end of the ask')


class TwoAtOnce(Holders):
    """A11-947, step 3: a second reading beside one of this code, never a third."""
    def test_beside_a_reading_that_wrote_its_line_a_second_one_leases_the_shards_that_one_leaves(self):
        for held, copies, cores in ((3, 3, 4), (4, 2, 3), (2, 4, 5)):
            with self.subTest(held=held):
                if os.path.exists(self.leases): os.remove(self.leases)
                holder = self.holding(how='written', shards=held)
                done = self.run_it(self.only())
                self.release(holder)      # before anything can fail: the next case's holder would wait for this one for ever
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertIn(f'--jobs={cores} --min-jobs=3 --memory={copies * 1037 + 1267}M --', self.asked()[0])

    def test_beside_a_reading_that_leaves_fewer_than_two_shards_a_second_one_waits(self):
        for held in (5, 8):
            with self.subTest(held=held):
                holder = self.holding(how='written', shards=held)
                done = self.run_it(self.only('--wait', '1'))
                self.assertEqual((done.returncode, self.asked()), (75, []), done.stderr)
                self.release(holder)

    def test_a_full_pass_waits_to_be_alone_and_is_never_narrowed(self):
        self.holding(how='written')
        done = self.run_it(self.full('--wait', '1'))
        self.assertEqual((done.returncode, self.asked()), (75, []), done.stderr)
        self.assertEqual(self.in_scope().returncode, 2)

    def test_beside_a_holder_that_left_no_line_or_anothers_a_second_one_waits(self):
        for line in ('', '1 3\n', f'{os.getpid()}\n'):
            with self.subTest(line=line):
                holder = self.holding()
                with open(self.lock, 'w') as f: f.write(line)
                done = self.run_it(self.only('--wait', '1'))
                self.assertEqual((done.returncode, self.asked()), (75, []), done.stderr)
                self.release(holder)

    def test_with_both_slots_held_a_third_asks_for_no_lease_and_is_told_of_both(self):
        first = self.holding(how='written')
        second = self.holding(ticket='A11-940', lock=self.second())
        done = self.run_it(self.only('--wait', '1'))
        self.assertEqual((done.returncode, self.asked()), (75, []), done.stderr)
        for words in (f"A11-941's reading (PID {first.pid}, ", f"A11-940's reading (PID {second.pid}, "):
            self.assertIn(words, done.stderr)

    def test_a_second_reading_in_the_same_loop_home_waits(self):
        self.holding(how='written')
        self.holding(ticket='A11-941', lock=os.path.join(self.home, 'loop', reading_turn.HOME_LOCK))
        done = self.run_it(self.only('--wait', '1'))
        self.assertEqual((done.returncode, self.asked()), (75, []), done.stderr)

    def test_with_no_shared_page_server_a_reading_runs_alone(self):
        self.shared_server('inactive')
        self.holding(how='written')
        done = self.run_it(self.only('--wait', '1'))
        self.assertEqual((done.returncode, self.asked()), (75, []), done.stderr)

    def test_nothing_new_joins_while_something_waits_to_be_alone(self):
        self.holding(how='written')
        waiting = self.start_it(self.full('--wait', '60'))
        self.wait_for(lambda: 'waiting for its turn' in self.output(), 'wait')
        self.assertEqual(reading_turn.room_beside(self.lock), 0)
        waiting.terminate(); waiting.wait()
        self.assertEqual(reading_turn.room_beside(self.lock), 3)

    def test_with_slot_2_alone_held_a_new_reading_waits_for_its_holder_to_take_slot_1(self):
        self.holding(lock=self.second())
        done = self.run_it(self.only('--wait', '1'))
        self.assertEqual((done.returncode, self.asked()), (75, []), done.stderr)
        self.assertEqual(self.in_scope().returncode, 2)

    def test_a_limit_of_one_takes_no_second_slot(self):
        self.holding(how='written')
        with mock.patch.object(reading_turn, 'READINGS_AT_ONCE', 1):
            self.assertEqual(reading_turn.room_beside(self.lock), 0)
        self.assertEqual(reading_turn.room_beside(self.lock), 3)

    def test_a_reading_that_cannot_run_beside_the_other_gives_its_lease_back_and_waits_until_it_is_alone(self):
        once = os.path.join(self.home, 'once')
        self.atomaut(f'[ -f "{once}" ] || {{ touch "{once}"; exit {reading_turn.NEEDS_ALONE}; }}\nexit 0')
        holder = self.holding(how='written')
        waiting = self.start_it(self.only('--wait', '60'))
        self.wait_for(lambda: 'waiting for its turn' in self.output(), 'wait')
        self.assertEqual(len(self.asked()), 1)
        self.release(holder)
        self.assertEqual(waiting.wait(30), 0, self.output())
        self.assertEqual(len(self.asked()), 2)

    def in_scope(self, started=''):
        """The run as it is under its lease and scope, with no pages: it takes its turn and ends."""
        env = {**kernel_says(self.home), reading_turn.STARTED: started, 'FROZEN_BIND': ''}
        return subprocess.run(['sh', SCRIPT, '--in-scope', os.path.join(self.home, 'out'), '--pass', '1', '--no-build', '--primary-only', '--full', 'a test'], env=env, capture_output=True, text=True, timeout=60)

    def few_in_scope(self, ports='18527', **more):
        """As `in_scope`, for a reading of a few pages: the selection is stood in for."""
        write_fake(self.bin, 'python3', f'case "$1 $2" in */only_pages.py\\ select) printf "%s\\n" "{self.home}/before" {ports} 18500; exit 0 ;; */replay_pass.py\\ commit) exit 0 ;; esac\nexec "{sys.executable}" "$@"')
        kernel = kernel_says(self.home)
        del kernel['FROZEN_HOME']      # the shared server's home is the default one; a run with another has no shared server and reads alone
        env = {**kernel, reading_turn.STARTED: '', 'FROZEN_BIND': '', 'PATH': f"{self.bin}:{kernel['PATH']}", **more}
        return subprocess.run(['sh', SCRIPT, '--in-scope', os.path.join(self.home, 'out'), '--pass', '1', '--no-build', '--only', '18527'], env=env, capture_output=True, text=True, timeout=60)

    def test_the_run_takes_the_second_slot_beside_a_reading_of_this_code_and_none_beside_two(self):
        self.holding(how='written')
        done = self.few_in_scope()
        self.assertNotIn('another reading is running', done.stderr)
        self.holding(ticket='A11-940', lock=self.second())
        done = self.few_in_scope()
        self.assertEqual(done.returncode, 2, done.stderr)
        self.assertIn('another reading is running', done.stderr)
        self.assertNotIn('--in-scope', done.stderr.split('another reading is running')[1])

    def test_more_than_8_copies_under_a_lease_take_no_second_slot(self):
        """A11-1090: their memory was measured alone, also where another reading took the turn between the wait and here."""
        self.holding(how='written', shards=2)
        many = ','.join(str(port) for port in range(18600, 18612))
        done = self.few_in_scope(many, SHARDS='12', ATOMAUT_BUDGET_JOBS='15')
        self.assertEqual(done.returncode, 2, done.stderr)
        self.assertIn('another reading is running', done.stderr)
        self.assertNotIn('another reading is running', self.few_in_scope(many, SHARDS='8', ATOMAUT_BUDGET_JOBS='10').stderr)

    def test_the_turn_is_given_the_copies_the_lease_carries_not_its_cores(self):
        """A11-1090: what a second reading may take beside this one is counted in copies."""
        self.few_in_scope(','.join(str(port) for port in range(18600, 18612)), ATOMAUT_BUDGET_JOBS='5')
        self.assertEqual(read(self.lock).split()[1], '4')
        self.few_in_scope(','.join(str(port) for port in range(18600, 18612)), SHARDS='3', ATOMAUT_BUDGET_JOBS='15')
        self.assertEqual(read(self.lock).split()[1], '3')

    def test_the_second_reading_takes_slot_1_once_it_is_free_and_lets_slot_2_go(self):
        first = self.holding(how='written')
        os.makedirs(os.path.dirname(self.second()), exist_ok=True)
        shell = subprocess.Popen(['sh', '-c', f'exec 9>> "{self.lock}" 8>> "{self.second()}"; flock -n 8; "{sys.executable}" "{TURN}" promote $$ 3 & echo held; read line'],
                                 stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env=self.env())
        self.addCleanup(shell.communicate); self.addCleanup(shell.kill)
        self.assertEqual(shell.stdout.readline(), 'held\n')
        self.assertTrue(reading_turn.is_held(self.second()))
        self.release(first)
        self.wait_for(lambda: not reading_turn.is_held(self.second()), 'slot 2 let go')
        self.assertTrue(reading_turn.is_held(self.lock))
        self.assertEqual(read(self.lock), f'{shell.pid} 3\n')
        self.assertEqual(reading_turn.room_beside(self.lock), 3)


# the board with a queue: the n-th lease `$READER` asks for is given when `grant.$READER.n` is there. A status in that file ends the ask with it, 77 after the run has left the line, as a run with a slot has
QUEUE = """echo "$READER" >> "$HOME/order"
grant="$HOME/grant.$READER.$(grep -cx "$READER" "$HOME/order")"
while [ -d "$HOME" ] && [ ! -f "$grant" ]; do sleep 0.05; done      # a test that has gone leaves no loop behind
status=$(cat "$grant")
[ "$status" != 77 ] || rm -f "$DEV_LOOP_PLACE"
[ -z "$status" ] || exit "$status"
while [ "$1" != -- ]; do shift; done; shift
exec "$@\""""
# reading_turn.py with a look every twentieth of a second
QUICKLY = 'import sys, reading_turn; reading_turn.LOOK_SECONDS = 0.05; sys.exit(reading_turn.main(sys.argv[1:]))'


class Readings(Holders):
    """The fixtures of a line of readings. They run dev_loop.sh up to its turn, and then stay until they are told to end."""
    def setUp(self):
        super().setUp()
        self.atomaut(QUEUE)
        self.atomaut_env = kernel_says(self.home)
        del self.atomaut_env['FROZEN_HOME']
        self.stand_in_python()
        # the first thing a run with its turn removes is its unfinished out dir: it says that it reads, stays, and ends there
        write_fake(self.bin, 'rm', 'case "$2" in *.unfinished) touch "$HOME/reading.$READER"; while [ -d "$HOME" ] && [ ! -f "$HOME/end.$READER" ]; do sleep 0.05; done; status="$(cat "$HOME/end.$READER")"; exit "${status:-3}" ;; esac\nexec /bin/rm "$@"')
        self.readings = []
        self.addCleanup(self.end_all)

    def stand_in_python(self, first_case=''):
        """The run's selection of pages is stood in for; `first_case` goes before those."""
        write_fake(self.bin, 'python3', f'case "$1 $2" in {first_case}*/only_pages.py\\ select) printf "%s\\n" "{self.home}/before" 18527,18521,18522 18500; exit 0 ;; */replay_pass.py\\ commit) exit 0 ;; esac\nexec "{sys.executable}" "$@"')

    def end_all(self):
        for name, process in self.readings:
            self.touch(f'end.{name}')
            process.kill(); process.wait()

    def path(self, name): return os.path.join(self.home, name)

    def touch(self, name, text=''):
        with open(self.path(name), 'w') as f: f.write(text)

    def grant(self, name, nth=1, status=''): self.touch(f'grant.{name}.{nth}', status)

    def order(self): return read(self.path('order')).split() if os.path.exists(self.path('order')) else []

    def loop_home(self, name): return self.path(f'loop-{name}')

    def reading(self, name, wait='60', alone=False, **more):
        """A reading of its own ticket and loop home, started as dev_loop.sh starts one."""
        out = self.path(f'out-{name}')
        run = ['sh', SCRIPT, '--in-scope', out, '--pass', '1', '--no-build', '--only', '18527']
        argv = [sys.executable, '-c', QUICKLY, 'start', self.lock, '--home', self.loop_home(name), '--wait', wait, '--min-copies', '2', '--copy-mib', '2304', '--copy-uses-mib', '1037',
                '--copy-cores-percent', '120', '--pages', '3', *(['--alone'] if alone else []), '--', *run]
        env = self.env(**{**self.atomaut_env, 'PATH': f"{self.bin}:{self.atomaut_env['PATH']}", 'DEV_LOOP_HOME': self.loop_home(name), 'PYTHONPATH': HERE, 'FROZEN_BIND': '', 'SHARDS': '3',
                          'READER': name, 'ATOMAUT_TICKET': name, **more})
        env.pop('FROZEN_HOME', None)
        output = open(self.path(f'output-{name}'), 'w'); self.addCleanup(output.close)
        process = subprocess.Popen(argv, env=env, stdout=output, stderr=output, cwd=self.home)
        self.readings.append((name, process))
        return process

    def said(self, name): return read(self.path(f'output-{name}'))

    def until(self, holds, what):
        end = time.monotonic() + 30
        while not holds():
            if time.monotonic() > end: self.fail(f'no {what}; asked: {self.order()}\n' + '\n'.join(f'{name}: {self.said(name)}' for name, _ in self.readings))
            time.sleep(0.05)

    def asks(self, *names): self.until(lambda: self.order() == list(names), f'leases asked for by {names}')

    def waits(self, name): self.until(lambda: 'waiting for its turn' in self.said(name), f'wait of {name}')

    def reads(self, name): self.until(lambda: os.path.exists(self.path(f'reading.{name}')), f'reading of {name}')

    def places(self): return reading_turn.numbers_in(reading_turn.line_of(self.lock))


class Line(Readings):
    """A11-1170: readings start in the order they arrived."""
    def test_a_later_reading_asks_for_no_lease_until_the_first_has_its_slot_and_then_reads_beside_it(self):
        first = self.reading('A')
        self.asks('A')
        self.grant('B')
        self.reading('B')
        self.waits('B')
        self.assertEqual(self.order(), ['A'])
        self.assertIn(f"behind A's reading (PID {first.pid}, ", self.said('B'))
        self.assertIn('which came first', self.said('B'))
        self.grant('A')
        self.reads('A'); self.reads('B')      # B while A still reads
        self.assertEqual(self.order(), ['A', 'B'])
        self.assertIsNone(first.poll())
        self.assertEqual(read(self.second()).strip(), '')      # slot 2's reading writes nothing there
        self.assertEqual(read(self.lock).split()[1], '3')
        self.assertEqual(self.places(), [])      # both runs left the line as they took their slots, and read on

    def test_several_later_readings_do_not_get_ahead_of_the_first_which_loses_no_turn(self):
        self.reading('A')
        self.asks('A')
        for name in 'BCD':
            self.grant(name)
            self.reading(name)
            self.waits(name)
        self.assertEqual(self.order(), ['A'])
        self.grant('A')
        self.reads('A'); self.reads('B')
        for ended, next_one in (('A', 'C'), ('B', 'D')):
            self.touch(f'end.{ended}')
            self.reads(next_one)
        self.assertEqual(self.order(), ['A', 'B', 'C', 'D'])
        self.assertNotIn('took the turn first', self.said('A'))

    def test_a_reading_that_loses_its_turn_is_still_ahead_of_one_that_came_after_it(self):
        self.reading('A')
        self.asks('A')
        self.grant('B')
        self.reading('B')
        self.waits('B')
        self.grant('A', status=str(reading_turn.LOST_TURN))
        self.asks('A', 'A')
        self.grant('A', 2)
        self.reads('A'); self.reads('B')
        self.assertEqual(self.order(), ['A', 'A', 'B'])

    def test_a_reading_that_must_be_alone_after_all_is_ahead_under_its_old_number_and_waits_to_be_alone(self):
        holder = self.holding(how='written')
        self.reading('A')
        self.asks('A')
        self.grant('B')
        self.reading('B')
        self.waits('B')
        self.grant('A', status=str(reading_turn.NEEDS_ALONE))
        self.until(lambda: 'cannot run beside' in self.said('A') and self.said('A').count('waiting for its turn') == 1, 'wait to be alone')
        self.until(lambda: reading_turn.room_beside(self.lock) == 0, 'A wanting to be alone')
        self.assertEqual(self.order(), ['A'])
        self.assertEqual(self.places(), [1, 2])
        self.release(holder)
        self.asks('A', 'A')

    def test_one_already_past_the_line_takes_one_slot_before_a_reading_that_must_be_alone_and_no_later_one_does(self):
        """The exception the ticket allows (Decisions, 2026-12-31), and its bound."""
        self.reading('A')
        self.asks('A')
        self.grant('A')
        self.reads('A')
        self.reading('B')
        self.asks('A', 'B')      # B has left the line for its lease
        self.touch('end.A', str(reading_turn.NEEDS_ALONE))
        self.asks('A', 'B', 'A')
        os.remove(self.path('end.A')); os.remove(self.path('reading.A'))
        self.grant('B')
        self.reads('B')      # the exception: B takes its slot first
        self.reading('C')
        self.waits('C')
        self.assertIn("behind A's reading", self.said('C'))
        self.assertEqual(self.places()[0], 1)      # A's old number
        self.grant('A', 2, status=str(reading_turn.LOST_TURN))      # A's run finds the slot taken
        self.until(lambda: "B's reading" in self.said('A'), 'A waiting for B')
        self.touch('end.B')
        self.asks('A', 'B', 'A', 'A')      # A is next, and C has asked for nothing
        self.assertNotIn('took the turn first', self.said('C'))

    def test_a_waiter_that_is_ended_or_killed_does_not_hold_up_the_next(self):
        for number, (sig, waiting_for) in enumerate((sig, what) for sig in (signal.SIGTERM, signal.SIGKILL) for what in ('turn', 'lease')):
            first, later = f'first{number}', f'later{number}'
            with self.subTest(sig.name, waiting_for=waiting_for):
                holder = self.holding() if waiting_for == 'turn' else None
                waiter = self.reading(first)
                if holder: self.waits(first)
                else: self.until(lambda: first in self.order(), 'ask of the first')
                self.reading(later)
                self.waits(later)
                self.assertNotIn(later, self.order())
                waiter.send_signal(sig); waiter.wait(30)
                if holder: self.release(holder)
                self.until(lambda: later in self.order(), 'ask of the next')
                self.end_all(); self.readings.clear()

    def test_an_earlier_reading_whose_home_is_busy_is_passed_over(self):
        self.holding(lock=os.path.join(self.loop_home('A'), reading_turn.HOME_LOCK))
        self.reading('A')
        self.waits('A')
        self.reading('B')
        self.asks('B')

    def test_the_first_reading_is_not_passed_over_while_its_own_run_has_its_home_and_not_yet_a_slot(self):
        # the run of A stays where it has taken its home and counts its copies, before it takes a slot
        self.stand_in_python('*/reading_turn.py\\ copies) [ "$READER" != A ] || { touch "$HOME/counting"; while [ -d "$HOME" ] && [ ! -f "$HOME/counted" ]; do sleep 0.05; done; } ;; ')
        self.reading('A')
        self.asks('A')
        self.grant('A')
        self.until(lambda: os.path.exists(self.path('counting')), "A's run to have its home")
        self.grant('B')
        self.reading('B')
        self.waits('B')
        self.assertEqual(self.order(), ['A'])
        self.touch('counted')
        self.reads('A'); self.reads('B')

    def test_an_earlier_reading_that_must_be_alone_is_not_passed_over_though_its_home_is_busy(self):
        self.holding(lock=os.path.join(self.loop_home('A'), reading_turn.HOME_LOCK))
        self.reading('A', alone=True)
        self.waits('A')
        self.reading('B')
        self.waits('B')
        self.assertEqual(self.order(), [])

    def test_behind_a_waiting_reading_one_that_may_not_wait_is_refused_and_names_it(self):
        first = self.reading('A')
        self.asks('A')
        for name, env in (('B', {}), ('C', {'ATOMAUT_BUDGET_RUN': '1:mine'})):
            with self.subTest(env=env):
                self.assertEqual(self.reading(name, wait='0', **env).wait(30), 2, self.said(name))
                self.assertIn(f"another reading is waiting: behind A's reading (PID {first.pid}, ", self.said(name))
        self.assertEqual((self.order(), self.places()), (['A'], [1]))

    def test_a_wait_that_runs_out_behind_another_names_it_and_asks_for_no_lease(self):
        first = self.reading('A')
        self.asks('A')
        self.assertEqual(self.reading('B', wait='1').wait(30), 75, self.said('B'))
        self.assertIn(f"waited 1 s for its turn, behind A's reading (PID {first.pid}, ", self.said('B'))
        self.assertIn('Nothing was read', self.said('B'))
        self.assertEqual((self.order(), self.places()), (['A'], [1]))

    def test_one_that_waits_to_be_alone_behind_another_does_not_keep_that_one_from_reading_beside(self):
        self.holding(how='written')
        self.reading('B')
        self.asks('B')
        self.reading('C', alone=True)
        self.waits('C')
        self.assertEqual(reading_turn.room_beside(self.lock), 3)

    def test_one_that_waits_to_be_alone_stops_saying_so_once_an_earlier_reading_can_start(self):
        self.holding(how='written')
        busy = self.holding(lock=os.path.join(self.loop_home('B'), reading_turn.HOME_LOCK))
        self.reading('B')
        self.waits('B')
        self.reading('C', alone=True)
        self.until(lambda: reading_turn.room_beside(self.lock) == 0, 'C wanting to be alone')
        self.release(busy)
        self.asks('B')
        self.until(lambda: reading_turn.room_beside(self.lock) == 3, 'C no longer wanting to be alone')

    def test_a_reading_leaves_the_line_however_it_starts_or_ends(self):
        self.atomaut('exit 0')      # a run that never takes its turn
        done = self.run_it(self.only())
        self.assertEqual((done.returncode, self.places()), (0, []), done.stderr)
        os.remove(os.path.join(self.bin, 'atomaut'))
        for env in ({}, {'ATOMAUT_BUDGET_RUN': '1:mine'}):
            with self.subTest(env=env):
                argv = [sys.executable, TURN, 'start', self.lock, '--home', self.loop_home('A'), '--wait', '0', '--min-copies', '2', '--copy-mib', '2304', '--copy-uses-mib', '1037', '--copy-cores-percent', '120',
                        '--', 'sh', '-c', f'echo "${{{reading_turn.PLACE}-none}}"']
                done = self.run_it((argv, self.env(**{reading_turn.PLACE: 'an earlier start', **env})))
                self.assertEqual((done.returncode, done.stdout, self.places()), (0, 'none\n', []), done.stderr)

    def test_readings_that_start_at_the_same_moment_get_different_numbers(self):
        code = 'import sys, reading_turn; sys.stdin.readline(); place = reading_turn.Place(sys.argv[1], ".", False); print(place.number, flush=True); sys.stdin.readline()'
        started = [subprocess.Popen([sys.executable, '-c', code, self.lock], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, env=self.env(PYTHONPATH=HERE)) for _ in range(12)]
        for process in started:
            self.addCleanup(process.communicate); self.addCleanup(process.kill)
        for process in started: process.stdin.write('go\n'); process.stdin.flush()
        self.assertEqual(sorted(int(process.stdout.readline()) for process in started), list(range(1, 13)))

    def test_numbers_only_grow_and_a_counter_that_cannot_be_read_goes_on_after_the_highest_place(self):
        for expected in (1, 2):
            with reading_turn.place_in_line(self.lock, self.home, False) as place: self.assertEqual(place.number, expected)
        with reading_turn.place_in_line(self.lock, self.home, False):
            with open(os.path.join(reading_turn.line_of(self.lock), 'counter'), 'w') as f: f.write('not a number')
            with reading_turn.place_in_line(self.lock, self.home, False) as later: self.assertEqual(later.number, 4)


# the board that gives every lease at once: the command runs in it
GIVEN = 'while [ "$1" != -- ]; do shift; done; shift\nexec "$@"'


class ExamReadings(Readings):
    """A11-1177: `production_exam.sh read` beside, behind and ahead of other readings. It runs as a person starts it, with a stand-in scope, up to its first step with pages, and stays there until it is told to end."""
    def setUp(self):
        super().setUp()
        self.stand_in_python(first_case=f'*/reading_turn.py\\ start) shift; exec "{sys.executable}" -c \'{QUICKLY}\' "$@" ;; ')
        # the scope: what it was asked is kept, and its command runs in place
        write_fake(self.bin, 'systemd-run', 'case " $* " in *" -- "*) ;; *) exit 0 ;; esac\n[ -z "$READER" ] || echo "$*" > "$HOME/scope.$READER"\nwhile [ "$1" != -- ]; do shift; done; shift\nexec "$@"')
        write_fake(self.bin, 'sh', 'case "$1" in */earlier_probes.sh) echo "$SHARDS" > "$HOME/shards.$READER"; touch "$HOME/reading.$READER"; '
                                   'while [ -d "$HOME" ] && [ ! -f "$HOME/end.$READER" ]; do sleep 0.05; done; exit 3 ;; esac\nexec /bin/sh "$@"')

    def exam_home(self, name, pages):
        """An exam's home whose two page lists, the frozen side's and the live side's, hold `pages` pages; none where `pages` is None."""
        home = self.path(f'exam-{name}'); os.makedirs(os.path.join(home, 'projects', '160', 'node_modules', '@playwright'), exist_ok=True)
        if pages is not None:
            sample = json.dumps({'sample': [{'url': f'http://10.1.2.3:{18100 + n}/', 'address': f'http://capture-host:{18100 + n}/'} for n in range(pages)]})
            for folder, listed in ((home, 'frozen-pages-real.json'), (self.path(f'results-{name}'), 'frozen-pages.json')):
                os.makedirs(folder, exist_ok=True)
                with open(os.path.join(folder, listed), 'w') as f: f.write(sample)
        return home

    def exam_env(self, name, pages, **more):
        env = self.env(**{'FROZEN_HOME': self.exam_home(name, pages), 'EXAM': 'wide-set-1', 'EXAM_RESULTS': self.path(f'results-{name}'), 'PYTHONPATH': HERE, 'READER': name, 'ATOMAUT_TICKET': name, **more})
        return {**env, 'PATH': f"{self.bin}:{env['PATH']}"}

    def exam(self, name, pages, side='frozen', **more):
        output = open(self.path(f'output-{name}'), 'w'); self.addCleanup(output.close)
        process = subprocess.Popen(['sh', EXAM, 'read', side, '160'], env=self.exam_env(name, pages, **more), stdout=output, stderr=output, cwd=self.home)
        self.readings.append((name, process))
        return process

    def end(self, name):
        self.touch(f'end.{name}')
        next(process for reader, process in self.readings if reader == name).wait(30)

    def alone(self):
        with mock.patch.dict(os.environ, {'HOME': self.home}): return reading_turn.read_alone()

    def replay_waits(self):
        """What why.py runs before it starts: whether it is still waiting after two seconds."""
        try: subprocess.run([sys.executable, TURN, 'wait', 'why'], env=self.env(), capture_output=True, timeout=2, check=True)
        except subprocess.TimeoutExpired: return True
        return False

    def test_a_few_pages_read_beside_another_reading_and_take_slot_1_when_it_ends(self):
        other = self.holding(how='written', shards=3)
        self.grant('few')
        few = self.exam('few', 14)
        self.reads('few')
        self.assertTrue(reading_turn.is_held(self.second()))
        self.release(other)
        self.wait_for(lambda: not reading_turn.is_held(self.second()), 'slot 2 let go')
        self.assertTrue(reading_turn.is_held(self.lock))
        self.assertEqual(read(self.lock).split()[1], '3')
        self.assertIsNone(few.poll())

    def test_a_dev_loop_reading_starts_beside_a_few_pages(self):
        self.grant('few'); self.grant('B')
        self.exam('few', 14)
        self.reads('few')
        self.reading('B')
        self.reads('B')
        self.assertTrue(reading_turn.is_held(self.second()))

    def test_beside_a_reading_of_4_shards_a_few_pages_take_the_2_it_leaves(self):
        self.holding(how='written', shards=4)
        self.grant('few')
        self.exam('few', 14)
        self.reads('few')
        self.assertEqual(read(self.path('shards.few')), '2\n')

    def test_a_few_pages_that_end_beside_another_reading_leave_nothing_waiting_for_its_slot(self):
        self.holding(how='written')
        self.grant('few')
        self.exam('few', 14)
        self.reads('few')
        self.end('few')
        self.wait_for(lambda: not reading_turn.is_held(self.second()), 'slot 2 let go')

    def test_a_few_pages_are_no_exam_to_a_replay_or_to_next_batch(self):
        self.grant('few')
        self.exam('few', 14)
        self.reads('few')
        self.assertIsNone(self.alone())
        self.assertFalse(self.replay_waits())
        self.assertTrue(next_batch.is_a_few_pages(reading_turn.holder_pid(self.lock)))

    def test_an_exam_is_waited_for_by_a_replay_and_is_no_few_pages_to_next_batch(self):
        self.grant('whole')
        self.exam('whole', 20)
        self.reads('whole')
        self.assertIsNotNone(self.alone())
        self.assertTrue(self.replay_waits())
        self.assertFalse(next_batch.is_a_few_pages(reading_turn.holder_pid(self.lock)))

    def test_a_holder_without_the_word_is_an_exam_as_before(self):
        """A branch from before A11-1177 gives itself no `--few`."""
        holder = subprocess.Popen([sys.executable, '-c', HOLDS, self.lock, 'hold', 'production_exam.sh', 'in-scope', 'frozen'], stdout=subprocess.PIPE, text=True, env=self.env())
        self.addCleanup(holder.communicate); self.addCleanup(holder.kill)
        self.assertEqual(holder.stdout.readline(), 'held\n')
        self.assertEqual(self.alone()[0], holder.pid)
        self.assertTrue(self.replay_waits())
        self.assertFalse(next_batch.is_a_few_pages(holder.pid))

    def test_an_exam_waits_for_each_slot(self):
        for slot, lock in (('1', self.lock), ('2', self.second())):
            with self.subTest(slot=slot):
                holder = self.holding(how='written', lock=lock)
                self.grant(slot)
                self.exam(slot, 20)
                self.waits(slot)
                self.assertEqual((self.order()[-1:], os.path.exists(self.path(f'reading.{slot}'))), (['1'] if slot == '2' else [], False))
                self.release(holder)
                self.reads(slot)
                self.end(slot)

    def test_nothing_joins_an_exam(self):
        self.grant('whole')
        self.exam('whole', 20)
        self.reads('whole')
        self.assertEqual(reading_turn.room_beside(self.lock), 0)
        self.assertEqual(read(self.lock), '')
        self.assertTrue(reading_turn.is_held(self.second()))
        self.grant('B'); self.grant('few')
        self.reading('B'); self.waits('B')
        self.exam('few', 14); self.waits('few')
        self.assertEqual(self.order(), ['whole'])
        self.end('whole')
        self.reads('B'); self.reads('few')

    def test_a_list_that_grew_into_an_exams_while_the_reading_waited_is_not_read_as_one(self):
        holders = [self.holding(), self.holding(lock=self.second())]
        self.grant('few')
        few = self.exam('few', 14)
        self.waits('few')
        self.exam_home('few', 20)
        for holder in holders: self.release(holder)
        self.assertEqual(few.wait(30), 1, self.said('few'))
        self.assertIn('the page list changed while this reading waited', self.said('few'))
        self.assertEqual(self.order(), ['few'])      # one lease, and no second wait

    def test_19_pages_are_a_few_and_20_or_a_missing_list_are_an_exam(self):
        self.holding(how='written')      # a few pages start beside it; an exam is refused
        self.atomaut()      # asked, and runs nothing
        for side in ('frozen', 'live'):
            for pages, status in ((19, 0), (20, 2), (None, 2)):
                with self.subTest(side=side, pages=pages):
                    env = self.exam_env(f'{side}-{pages}', pages, LOCK_WAIT_SECONDS='0', READER='')
                    done = subprocess.run(['sh', EXAM, 'read', side, '160'], env=env, capture_output=True, text=True, timeout=60, cwd=self.home)
                    self.assertEqual(done.returncode, status, done.stderr)

    def assert_in_order(self, *names):
        """Readings that arrive while both slots are held start in the order they came."""
        holders = [self.holding(), self.holding(lock=self.second())]
        start = {'few': lambda: self.exam('few', 14), 'whole': lambda: self.exam('whole', 20), 'loop': lambda: self.reading('loop')}
        for name in names:
            self.grant(name)
            start[name]()
            self.waits(name)
        for holder in holders: self.release(holder)
        for name in names:
            self.reads(name)
            self.end(name)
        self.assertEqual(self.order(), list(names))

    def test_a_few_pages_then_an_exam_then_a_dev_loop_reading_start_in_that_order(self): self.assert_in_order('few', 'whole', 'loop')

    def test_an_exam_then_a_dev_loop_reading_then_a_few_pages_start_in_that_order(self): self.assert_in_order('whole', 'loop', 'few')

    def test_a_dev_loop_reading_then_a_few_pages_then_an_exam_start_in_that_order(self): self.assert_in_order('loop', 'few', 'whole')

    def test_the_scope_of_a_few_pages_holds_its_share_and_an_exams_what_is_free(self):
        self.free_memory(64)
        copy, free = 2304 * 1024 ** 2, 56 * 1024 ** 3      # of the 64 GiB free, the host keeps 8
        for name, pages, env, high, lease in (('three', 14, {}, 3 * copy, '--jobs=4 --min-jobs=3 --memory=4378M'), ('one', 1, {}, copy, '--jobs=2 --min-jobs=2 --memory=2304M'),
                                              ('lowered', 14, {'SHARDS': '8'}, 3 * copy, '--jobs=4 --min-jobs=3 --memory=4378M'), ('single', 14, {'SHARDS': '1'}, copy, '--jobs=2 --min-jobs=2 --memory=2304M'),
                                              ('exam', 24, {}, free, '--jobs=10 --min-jobs=5 --memory=18432M'), ('sharded', 24, {'SHARDS': '2'}, free, '--jobs=10 --min-jobs=5 --memory=9563M')):
            with self.subTest(name):
                if os.path.exists(self.leases): os.remove(self.leases)
                self.atomaut(GIVEN)
                self.exam(name, pages, **env)
                self.reads(name)
                self.assertIn(f'-p MemoryHigh={high} ', read(self.path(f'scope.{name}')))
                self.assertEqual(len(self.asked()), 1)      # one lease for the reading
                self.assertIn(f'budget run --name=foresay-reading {lease} -- ', self.asked()[0])
                self.assertEqual('SHARDS=8 lowered to 3' in self.said(name), name == 'lowered', self.said(name))
                self.end(name)

    def test_a_refusal_names_the_script_that_was_started(self):
        self.holding()
        done = subprocess.run(['sh', EXAM, 'read', 'frozen', '160'], env=self.exam_env('whole', 20, ATOMAUT_BUDGET_RUN='1', READER=''), capture_output=True, text=True, timeout=60, cwd=self.home)
        self.assertEqual(done.returncode, 2, done.stderr)
        self.assertIn('production_exam.sh: another reading is running: ', done.stderr)
        self.assertIn('run production_exam.sh outside it', done.stderr)


class Builds(Holders):
    def test_what_reads_pins_json_waits_for_a_build_of_the_same_tree(self):
        tree = os.path.join(self.home, 'tree'); subprocess.run(['git', 'init', '-q', tree], check=True)
        with open(SCRIPT, encoding='utf-8') as f: script = f.read()
        unbuilt = next(line for line in script.splitlines() if line.startswith('unbuilt()'))
        holder = self.holding(lock=os.path.join(tree, '.git', 'foresay-build.lock'))
        reading = self.start_it((['sh', '-c', f'MW="{tree}"\n{unbuilt}\nunbuilt echo read'], self.env()))
        time.sleep(1)
        self.assertIsNone(reading.poll(), self.output())
        self.release(holder)
        self.assertEqual((reading.wait(30), self.output()), (0, 'read\n'))
        self.assertEqual(re.findall(r'(\S+) python3 "\$HERE/replay_pass\.py" (?:commit|meta|index)', script), ['COMMIT="$(unbuilt', 'unbuilt', 'unbuilt', 'unbuilt'])

    def test_two_builds_from_one_working_tree_do_not_overlap(self):
        """The loop's build and the exam's write one pins.json: each waits for the tree's build lock."""
        agreement = os.path.join(self.home, 'tree', 'middleware', 'agreement')
        shutil.copytree(HERE, agreement, ignore=shutil.ignore_patterns('__pycache__', 'fixtures'))
        subprocess.run(['git', 'init', '-q', os.path.join(self.home, 'tree')], check=True)
        lock = os.path.join(self.home, 'tree', '.git', 'foresay-build.lock')
        for script, function in ((SCRIPT, 'build_and_install'), (EXAM, 'build')):
            with self.subTest(os.path.basename(script)):
                built = os.path.join(self.home, f'built-{function}')
                write_fake(self.bin, 'sh', f'case "$1" in */bundle/build.sh) echo built >> "{built}"; exit 1 ;; esac\nexec /bin/sh "$@"\n')
                code = 'set -eu\nOUT="$HOME/out"; HOME_DIR="$HOME/loop"; MW="$HOME/tree/middleware"; UNFINISHED_BUILD="$HOME_DIR/build.unfinished"; BUILDS=""; MIRROR=""\nmkdir -p "$OUT"; stamp() { :; }\n' \
                    + subprocess.run(['sed', '-n', f'/^{function}()/,/^}}/p', script], capture_output=True, text=True, check=True).stdout + f'{function}\n'
                holder = self.holding(lock=lock)
                building = self.start_it((['/bin/sh', '-c', code], self.env()))
                time.sleep(1)
                waited = (building.poll(), os.path.exists(built))
                self.release(holder)
                building.wait(30)
                self.assertEqual((waited, read(built)), ((None, False), 'built\n'), self.output())


class WhatRunsAlone(Holders):
    """unexplained_split.sh serves the saved pages while a browser presses: no reading runs beside it."""
    def split(self):
        out, readings = os.path.join(self.home, 'out'), os.path.join(self.home, 'readings')
        for folder in (out, readings): os.makedirs(folder, exist_ok=True)
        return subprocess.run(['sh', SPLIT, out, readings], env=self.env(), capture_output=True, text=True, timeout=60)

    def test_the_unexplained_split_is_refused_while_a_reading_holds_the_second_slot(self):
        with open(self.lock, 'w') as f: f.write('4321 3\n')
        self.holding(ticket='A11-940', lock=self.second())
        done = self.split()
        self.assertEqual(done.returncode, 2, done.stderr)
        self.assertIn('a reading is running, and this runs alone: A11-940', done.stderr)
        self.assertEqual(read(self.lock), '4321 3\n', 'a refused run emptied the line that lets a second reading join the first')

    def test_the_unexplained_split_holds_both_slots_and_leaves_no_line_a_reading_could_join(self):
        with open(self.lock, 'w') as f: f.write('4321 3\n')
        seen = os.path.join(self.home, 'seen')
        looks = f'flock -n "{self.lock}" true || echo slot 1 held; flock -n "{self.second()}" true || echo slot 2 held; echo "line: $(cat "{self.lock}")"'
        write_fake(self.bin, 'python3', f'case "$1" in */unexplained_split.py) {{ {looks}; }} > "{seen}"; exit 7 ;; esac\nexec "{sys.executable}" "$@"')
        done = self.split()
        self.assertEqual((done.returncode, read(seen)), (7, 'slot 1 held\nslot 2 held\nline: \n'), done.stderr)


class UnderALease(Loop):
    """The whole start as `atomaut budget run` makes it: the command in a scope of its own, with a process waiting on it."""
    def setUp(self):
        super().setUp()
        self.stand_in('atomaut', f'echo "$@" >> "{self.home}/leases"\nwhile [ "$1" != -- ]; do shift; done; shift\n{" ".join(IN_A_SCOPE)} --unit="run-a11-947-test-$$-$(date +%s%N).scope" "$@"\n')

    def under_a_lease(self): return self.full(PATH=f'{self.bin}:{path_without_atomaut()}')

    def test_a_pass_that_is_killed_under_its_own_lease_leaves_no_process_and_no_half_result(self):
        for sig, status in ENDINGS[:2]:
            with self.subTest(sig.name):
                self.forget()
                done = self.under_a_lease()
                self.wait_until_ready()
                done.send_signal(sig)
                self.assertEqual(done.wait(30), status, self.output())
                self.assert_nothing_is_left()
                self.assertFalse(os.path.exists(self.readings))
                self.wait_for('the lock to be free', self.lock_is_free)
        self.assertEqual(len(lines_of(os.path.join(self.home, 'leases'))), 2)

    def lock_is_free(self):
        with open(os.path.join(self.home, '.local/share/a11ign/dev-loop-reading.lock'), 'a') as lock:
            try: fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError: return False
        return True


def lines_of(path): return read(path).splitlines()


class NoLeaseRoundTheWait(unittest.TestCase):
    def test_no_script_puts_a_reading_or_its_lock_under_a_lease_of_its_own(self):
        wraps = re.compile(r'budget\s+run.*(dev_loop\.sh|production_exam\.sh"?\s+read|dev-loop-reading)')
        found = [f'{os.path.basename(path)}: {line.strip()}' for path in glob.glob(os.path.join(HERE, '*.sh')) for line in read(path).splitlines()
                 if wraps.search(line) and not line.lstrip().startswith('#')]
        self.assertEqual(found, [])


if __name__ == '__main__': unittest.main()
