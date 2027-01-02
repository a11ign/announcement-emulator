"""systemd-run --user --scope --collect python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_pass_scope.py'   (from the repository root)

Run it, and every mutation check, in a scope of its own as above: a stand-in that runs without the scope it should have is in the caller's group.

A11-874: a pass leaves nothing running however it ends, and what a failed one wrote is never where a finished one's results are. The scopes here are real, made by the repository's own scripts as a pass makes them; the
projects, the browser's side and the scoring are stand-ins. They need a user service manager: without one they are skipped, or fail where PASS_SCOPE_REQUIRED=1 is set. No test uses this host's home, its reading lock or
its ports, and each clears only the scopes it made: `clear_scopes` kills no group that `why_not_clear` names a reason for, and fails the test instead."""
import json, os, shutil, signal, subprocess, sys, tempfile, time, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import quiet_monitoring  # noqa: E402,F401
import pass_scope
import reading_turn

SUPERVISOR = os.path.join(HERE, 'pass_scope.py')
os.environ.setdefault('XDG_RUNTIME_DIR', f'/run/user/{os.getuid()}')
IN_A_SCOPE = ['systemd-run', '--user', '--scope', '--quiet', '--collect']


def no_scopes():
    """Why no scope can be made here, or None."""
    try: done = subprocess.run([*IN_A_SCOPE, 'true'], capture_output=True, text=True, timeout=30)
    except OSError as e: return str(e)
    return None if done.returncode == 0 else done.stderr.strip() or f'exit {done.returncode}'


WHY_NOT = no_scopes()


def write(path, text, mode=0o644):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f: f.write(text)
    os.chmod(path, mode)
    return path


def write_json(path, value): return write(path, json.dumps(value))


def read(path):
    with open(path, encoding='utf-8') as f: return f.read()


def lines(path): return read(path).split() if os.path.exists(path) else []


def alive(pid):
    try: return read(f'/proc/{pid}/stat').rsplit(')', 1)[1].split()[0] != 'Z'
    except (FileNotFoundError, ProcessLookupError): return False      # the second where the process is reaped between the open and the read


def scopes_there():
    """Every scope of the host, as it is now."""
    return {os.path.join(folder, name) for folder, names, _ in os.walk(pass_scope.CGROUPS) for name in names if name.endswith('.scope')}


def why_not_clear(group, there_before):
    """Why a test's clean-up may not kill the group, or None."""
    group = os.path.normpath(group)
    if refused := pass_scope.why_not_kill(group): return refused
    own = pass_scope.group_of()
    if own == group or own.startswith(group + os.sep): return f'{group} holds the test itself'
    if group in there_before: return f'{group} was there before the test'
    return None


def clear_scopes(scopes, there_before):
    """Kills each group of `scopes` (as `/proc/<pid>/cgroup` names it) that this test may kill, and returns why it left the others."""
    refused = []
    for scope in scopes:
        group = pass_scope.CGROUPS + scope
        if not os.path.exists(group): continue      # it is gone, which is what was asked
        if why := why_not_clear(group, there_before): refused.append(why); continue
        try: write(os.path.join(group, 'cgroup.kill'), '1')
        except OSError: pass      # it ended meanwhile
    return refused


def parent_of(pid): return int(read(f'/proc/{pid}/stat').rsplit(')', 1)[1].split()[1])


def is_child_in_own_session(pid, parent):
    try: fields = read(f'/proc/{pid}/stat').rsplit(')', 1)[1].split()
    except (FileNotFoundError, ProcessLookupError): return False
    return int(fields[1]) == parent and int(fields[3]) == pid


class Scoped(unittest.TestCase):
    """A temporary home, the processes and scopes a stand-in says it made (`pids`, `scopes`), and the pass started in it."""
    def setUp(self):
        if WHY_NOT:
            if os.environ.get('PASS_SCOPE_REQUIRED') == '1': self.fail(f'no scope can be made here: {WHY_NOT}')
            self.skipTest(f'no scope can be made here: {WHY_NOT}')
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup)
        self.home = os.path.realpath(folder.name)
        self.pids, self.scopes = os.path.join(self.home, 'pids'), os.path.join(self.home, 'scopes')
        self.there_before = scopes_there()
        self.addCleanup(self.clear)
        # what a stand-in process of a pass leaves behind: a server that detached itself and one that ignores SIGTERM, each said in `pids`, and the scope it runs in, in `scopes`
        self.leave = (f'cut -d: -f3 /proc/self/cgroup >> "{self.scopes}"\n'
                      f'setsid sleep 300 > /dev/null 2>&1 & echo $! >> "{self.pids}"\n'
                      f'sh -c \'trap "" TERM; exec sleep 300\' > /dev/null 2>&1 & echo $! >> "{self.pids}"\n')

    def clear(self):
        # a refusal means a stand-in ran without a scope of its own, which is what these tests look for
        if refused := clear_scopes(lines(self.scopes), self.there_before): self.fail('not killed: ' + '; '.join(refused))

    def start(self, argv, env=None):
        output = open(os.path.join(self.home, 'output'), 'a', encoding='utf-8'); self.addCleanup(output.close)      # a file, not a pipe: what a pass left behind would hold a pipe open
        # no lease of the caller's unless a test gives one: a suite run under `budget run` has a real one round it (A11-1239)
        done = subprocess.Popen(argv, stdout=output, stderr=output, env={**os.environ, 'PASS_SCOPE_GRACE': '2', 'ATOMAUT_BUDGET_MEMORY': '', **(env or {})}, cwd=self.home, start_new_session=True)
        self.addCleanup(done.wait); self.addCleanup(done.kill)
        return done

    def output(self): return read(os.path.join(self.home, 'output'))

    def wait_for(self, what, holds, seconds=30):
        end = time.monotonic() + seconds
        while not holds():
            if time.monotonic() > end: self.fail(f'no {what} after {seconds} s:\n{self.output() if os.path.exists(os.path.join(self.home, "output")) else ""}')
            time.sleep(0.05)

    def assert_nothing_is_left(self, at_least=2):
        started = [int(p) for p in lines(self.pids)]
        self.assertGreaterEqual(len(started), at_least, self.output())
        self.wait_for('end of every process of the pass', lambda: not any(map(alive, started)), 10)
        self.wait_for('end of the scope', lambda: not any(os.path.exists('/sys/fs/cgroup' + s) for s in lines(self.scopes)), 10)

    def assert_the_lock_is_free(self, seconds=10):
        """The reading's lock is let go within the time its processes have to end. A process that keeps it is named: what it was is all that tells a slow end from one that was left."""
        path = os.path.join(self.home, '.local/share/a11ign/dev-loop-reading.lock')
        try: self.wait_for('release of the reading lock', lambda: not reading_turn.is_held(path), seconds)
        except AssertionError as late:
            holder = reading_turn.holder_pid(path)
            raise AssertionError(f'the reading lock is still held by {reading_turn.describe(holder) if holder else "a process that is not seen"}: {late}') from None

    def supervised(self, body, *words):
        """The start of a pass as the scripts make it, over a body of shell."""
        script = write(os.path.join(self.home, 'body.sh'), body)
        return ['sh', '-c', f'HERE="{HERE}"; . "$HERE/pass_scope.sh"; exec_in_pass_scope "" sh "{script}" "$@"', 'pass', *words]


class TheReadingLock(Scoped):
    def hold(self, seconds):
        lock = write(os.path.join(self.home, '.local/share/a11ign/dev-loop-reading.lock'), '')
        self.start(['flock', '--no-fork', lock, 'sh', '-c', f'touch "{self.home}/held"; exec sleep {seconds}'])
        self.wait_for('hold of the lock', lambda: os.path.exists(os.path.join(self.home, 'held')))

    def test_one_let_go_a_moment_after_the_end_is_waited_for(self):
        self.hold(1)
        self.assert_the_lock_is_free()

    def test_one_that_is_kept_fails_and_names_its_holder(self):
        self.hold(300)
        with self.assertRaisesRegex(AssertionError, r'still held by .*PID \d+, sleep 300'): self.assert_the_lock_is_free(seconds=0.2)


class Alive(unittest.TestCase):
    def test_a_process_reaped_while_its_stat_is_read_is_not_alive(self):
        with mock.patch(f'{__name__}.read', side_effect=ProcessLookupError(3, 'No such process')):
            self.assertFalse(alive(1))


class Guard(unittest.TestCase):
    """What may be killed, over made-up groups and processes: no scope is made and nothing is signalled."""
    SERVICE = '/user.slice/user@1000.service'
    SLICE = SERVICE + '/app.slice'
    MINE, PARENT, ROOT_SCOPE = SLICE + '/run-mine.scope', SLICE + '/run-parent.scope', SLICE + '/run-above.scope'

    def setUp(self):
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup)
        self.cgroups, proc = os.path.join(folder.name, 'cgroup'), os.path.join(folder.name, 'proc')
        for name, value in (('CGROUPS', self.cgroups), ('PROC', proc)):
            patch = mock.patch.object(pass_scope, name, value); patch.start(); self.addCleanup(patch.stop)
        # this process under 20, under 10, which is in a group below ROOT_SCOPE
        for pid, parent, group in (('self', 20, self.MINE), (os.getpid(), 20, self.MINE), (20, 10, self.PARENT), (10, 0, self.ROOT_SCOPE + '/below')):
            write(os.path.join(proc, str(pid), 'status'), f'Name:\tx\nPPid:\t{parent}\n'); write(os.path.join(proc, str(pid), 'cgroup'), f'0::{group}\n')

    def group(self, name):
        write(os.path.join(self.cgroups + name, 'cgroup.kill'), '')
        return self.cgroups + name

    def assert_refused(self, name, why, there_before=()):
        group = self.group(name)
        refused = clear_scopes([name], {self.cgroups + n for n in there_before})
        self.assertEqual(len(refused), 1, name)
        self.assertIn(why, refused[0])
        self.assertEqual(read(os.path.join(group, 'cgroup.kill')), '', name)

    def test_the_tests_own_group(self): self.assert_refused(self.MINE, 'holds the test itself')

    def test_a_parents_group(self): self.assert_refused(self.PARENT, 'holds process 20')

    def test_a_group_above_a_parents(self): self.assert_refused(self.ROOT_SCOPE, 'holds process 10')

    def test_a_service_and_a_slice(self):
        for name in (self.SERVICE, self.SLICE): self.assert_refused(name, 'is not a run-*.scope')

    def test_a_scope_that_was_there_before(self):
        name = self.SLICE + '/run-other.scope'
        self.assert_refused(name, 'was there before', there_before=[name])

    def test_a_budget_scope_is_a_pass_supervisors_only_with_with(self):
        name = self.SLICE + '/agent-org-run-A11_1-cmd-1.scope'
        self.assert_refused(name, 'is not a run-*.scope')
        self.assertIn('is not a run-*.scope', pass_scope.why_not_kill(self.group(name)))
        self.assertIsNone(pass_scope.why_not_kill(self.group(name), '*.scope'))
        self.assertIn('holds process 20', pass_scope.why_not_kill(self.group(self.PARENT), '*.scope'))

    def test_a_scope_of_the_tests_own_is_the_one_that_is_killed(self):
        name = self.SLICE + '/run-made.scope'
        group = self.group(name)
        self.assertEqual(clear_scopes([name], set()), [])
        self.assertEqual(read(os.path.join(group, 'cgroup.kill')), '1')

    def test_the_supervisor_refuses_before_it_starts_anything(self):
        with mock.patch.object(pass_scope, 'start_watcher') as watcher, mock.patch.object(pass_scope, 'members', return_value={os.getpid()}), mock.patch.object(pass_scope, 'supervise') as supervise:
            write(os.path.join(pass_scope.PROC, 'self', 'cgroup'), f'0::{self.PARENT}\n')
            with self.assertRaises(SystemExit) as stopped: pass_scope.run(['true'])
        self.assertIn('holds process 20', str(stopped.exception))
        watcher.assert_not_called(); supervise.assert_not_called()


ENDINGS = ((signal.SIGKILL, -9), (signal.SIGTERM, 143), (signal.SIGINT, 130), (signal.SIGHUP, 129))


class Supervisor(Scoped):
    def body(self, ending):
        return f'trap \'echo run >> "{self.home}/trap"; exit 130\' INT TERM\n{self.leave}touch "{self.home}/ready"\n{ending}\n'

    def test_every_way_of_ending_it_leaves_nothing_and_says_which_it_was(self):
        for sig, status in ENDINGS:
            with self.subTest(sig.name):
                for name in ('ready', 'trap', 'pids', 'scopes'):
                    if os.path.exists(os.path.join(self.home, name)): os.remove(os.path.join(self.home, name))
                done = self.start(self.supervised(self.body('sleep 300')))
                self.wait_for('pass', lambda: os.path.exists(os.path.join(self.home, 'ready')))
                done.send_signal(sig)
                self.assertEqual(done.wait(30), status, self.output())
                self.assert_nothing_is_left()
                self.assertEqual(os.path.exists(os.path.join(self.home, 'trap')), sig != signal.SIGKILL)

    def test_a_pass_that_ends_by_itself_keeps_its_status_and_leaves_nothing(self):
        done = self.start(self.supervised(self.body('exit 7')))
        self.assertEqual(done.wait(30), 7, self.output())
        self.assert_nothing_is_left()

    def test_a_caller_with_no_slice_to_hand_on_still_has_its_pass(self):
        # as systemd-run answers a CI runner's service, which is in no slice of the user manager
        refuses = 'case " $* " in *" --slice-inherit "*) echo "Failed to get PID slice" >&2; exit 1 ;; esac\n'
        write(os.path.join(self.home, 'bin', 'systemd-run'), f'#!/bin/sh\n{refuses}exec "{shutil.which("systemd-run")}" "$@"\n', 0o755)
        done = self.start(self.supervised(self.body('exit 7')), {'PATH': f'{self.home}/bin:{os.environ["PATH"]}'})
        self.assertEqual(done.wait(30), 7, self.output())
        self.assert_nothing_is_left()

    def test_a_signal_leaves_a_subshells_trap_time_to_finish(self):
        body = f'(trap \'sleep 0.5; echo restored > "{self.home}/restored"\' EXIT; trap "exit 130" INT TERM; touch "{self.home}/ready"; sleep 300)\n'
        done = self.start(self.supervised(body))
        self.wait_for('pass', lambda: os.path.exists(os.path.join(self.home, 'ready')))
        done.terminate()
        self.assertEqual(done.wait(30), 143, self.output())
        self.assertTrue(os.path.exists(os.path.join(self.home, 'restored')))

    def test_the_command_keeps_the_descriptors_it_was_started_with(self):
        script = write(os.path.join(self.home, 'body.sh'), f'echo held >&9\n')
        done = self.start(['sh', '-c', f'exec 9> "{self.home}/nine"; HERE="{HERE}"; . "$HERE/pass_scope.sh"; exec_in_pass_scope "" sh "{script}"'])
        self.assertEqual(done.wait(30), 0, self.output())
        self.assertEqual(read(os.path.join(self.home, 'nine')), 'held\n')

    def test_a_group_that_holds_another_process_is_refused_and_nothing_in_it_is_killed(self):
        script = (f'cut -d: -f3 /proc/self/cgroup >> "{self.scopes}"; sleep 300 > /dev/null 2>&1 & echo $! >> "{self.pids}"\n'
                  f'exec "{sys.executable}" "{SUPERVISOR}" run -- touch "{self.home}/ran"\n')
        self.assertEqual(self.start([*IN_A_SCOPE, 'sh', '-c', script]).wait(30), 1, self.output())
        self.assertTrue(alive(int(lines(self.pids)[0])))
        self.assertFalse(os.path.exists(os.path.join(self.home, 'ran')))
        self.assertIn('other processes are in', self.output())


class Descriptors(Scoped):
    def test_the_watcher_holds_no_lock_of_the_caller(self):
        """A lock the caller holds on a descriptor, as the exam's shell holds its reading locks: the pass's watcher outlives the pass for a moment, and must not hold it (A11-1070)."""
        lock, body_pid = os.path.join(self.home, 'reading.lock'), os.path.join(self.home, 'body_pid')
        self.start(['sh', '-c', f'exec 9>> "{lock}"; exec "$@"', 'holder', *self.supervised(f'{self.leave}echo $$ > "{body_pid}"; exec sleep 300')])
        self.wait_for('the body', lambda: lines(body_pid))
        body = int(lines(body_pid)[0])
        supervisor = parent_of(body)

        def watchers(): return [pid for pid in map(int, filter(str.isdigit, os.listdir('/proc'))) if pid != body and is_child_in_own_session(pid, supervisor)]
        self.wait_for('the watcher', watchers)
        holds = lambda pid: any(os.path.realpath(f'/proc/{pid}/fd/{fd}') == lock for fd in os.listdir(f'/proc/{pid}/fd'))
        self.assertTrue(holds(supervisor) and holds(body), 'the pass itself holds its caller\'s lock')
        (watcher,) = watchers()
        self.wait_for('the watcher to let go of the lock', lambda: not holds(watcher), 10)


class With(Scoped):
    def test_a_command_in_a_scope_of_its_own_ends_when_the_pass_is_killed(self):
        first = self.start(self.supervised(f'touch "{self.home}/ready"; sleep 300\n'))
        self.wait_for('pass', lambda: os.path.exists(os.path.join(self.home, 'ready')))
        shard = write(os.path.join(self.home, 'shard.sh'), self.leave + f'touch "{self.home}/shard-ready"; sleep 300\n')
        self.start([*IN_A_SCOPE, sys.executable, SUPERVISOR, 'run', '--with', str(first.pid), '--', 'sh', shard])
        self.wait_for('shard', lambda: os.path.exists(os.path.join(self.home, 'shard-ready')))
        first.kill()
        self.assert_nothing_is_left()

    def test_a_command_in_the_passs_own_scope_is_run_as_it_is(self):
        done = self.start(self.supervised(f'"{sys.executable}" "{SUPERVISOR}" run --with "$PASS_SCOPE_MAIN" -- touch "{self.home}/ran"\n'))
        self.assertEqual(done.wait(30), 0, self.output())
        self.assertTrue(os.path.exists(os.path.join(self.home, 'ran')))


MIB = 1024 * 1024


def takes(mib, then='time.sleep(300)'):
    """The words of a process that holds `mib` MiB, written to, and then does `then`."""
    return f'"{sys.executable}" -c "import time; held = b\'x\' * ({mib} * {MIB}); {then}"'


class Leased(Scoped):
    """A11-1239: a pass inside a lease. The lease is stood in for by a scope with a limit of its own and $ATOMAUT_BUDGET_MEMORY, in a slice only this test uses, so that no other pass's slice is near."""
    def setUp(self):
        super().setUp()
        self.parent = f'passtest{os.getpid()}.slice'
        self.lease_file = os.path.join(self.home, 'lease')
        self.addCleanup(self.remove_slices)

    def remove_slices(self):
        made = [name for _, names, _ in os.walk(pass_scope.CGROUPS) for name in names if name.startswith(self.parent.removesuffix('.slice')) and name.endswith('.slice')]
        for name in sorted(made, key=len, reverse=True):
            for verb in ('stop', 'revert'): subprocess.run(['systemctl', '--user', verb, name], capture_output=True, check=False)

    def lease(self, body, mib=300, env=None, properties=(), before=''):
        """A pass over `body` started as `budget run` starts a command: in a scope that `mib` MiB caps (none: no cap)."""
        script = write(os.path.join(self.home, 'body.sh'), body)
        command = write(os.path.join(self.home, 'command.sh'), f'echo "/sys/fs/cgroup$(cut -d: -f3 /proc/self/cgroup)" > "{self.lease_file}"\n{before}\nHERE="{HERE}"; . "$HERE/pass_scope.sh"; exec_in_pass_scope "" sh "{script}"\n')
        cap = [] if mib is None else ['-p', f'MemoryMax={mib * MIB}', '-p', 'MemorySwapMax=0']
        # a name of its own, as `budget run` gives: the pass's scope is asked for by the same process, and systemd would name both alike
        return self.start([*IN_A_SCOPE, f'--slice={self.parent}', f'--unit={self.parent.removesuffix(".slice")}-lease{time.monotonic_ns()}', *cap, *properties, 'sh', command], {'ATOMAUT_BUDGET_MEMORY': str((mib or 300) * MIB), 'ATOMAUT_BUDGET_JOBS': '3', **(env or {})})

    def copy(self, name, words, own_mib):
        """The line of a pass's body that starts `words` as copy_limit.py starts a copy: in a scope of its own beside the pass's, under its own limit."""
        script = write(os.path.join(self.home, f'{name}.sh'), f'cut -d: -f3 /proc/self/cgroup >> "{self.scopes}"\necho $$ >> "{self.pids}"\nexec {words}\n')
        return (f'systemd-run --user --scope --quiet --collect --slice-inherit -p MemoryMax={own_mib * MIB} -p MemorySwapMax=0 -p OOMPolicy=continue '
                f'"{sys.executable}" "{SUPERVISOR}" run --with "$PASS_SCOPE_MAIN" -- sh "{script}"')

    def held(self, name): return read(os.path.join(self.home, name)).strip()

    READ_BACK = ('G=/sys/fs/cgroup$(cut -d: -f3 /proc/self/cgroup); S=$(dirname "$G")\n'
                 'for f in memory.max memory.swap.max; do cat "$G/$f" > "{home}/scope.$f"; cat "$S/$f" > "{home}/slice.$f"; done\n'
                 'cat "$S/cpu.weight" > "{home}/weight"; echo "$S" > "{home}/slice"\n'
                 'systemctl --user show -p PartOf --value "$(basename "$G")" > "{home}/partof"\n')

    def test_two_copies_under_their_own_limits_are_held_together_to_the_lease(self):
        words = takes(120)
        done = self.lease(f'{self.leave}{self.copy("one", words, 200)} &\n{self.copy("two", words, 200)} &\nwait\nsleep 300\n', mib=200)
        # the kernel picks which process of the group it ends: a copy, and the supervisor then ends with 137, or the supervisor itself
        self.assertIn(done.wait(60), (137, -signal.SIGKILL), self.output())
        self.assert_the_cap_is_said_once()
        self.assert_nothing_is_left(at_least=3)

    def assert_the_cap_is_said_once(self):
        said = 'the pass reached the memory cap of its lease, 0.2 GB'
        self.wait_for('line that names the cap', lambda: said in self.output(), 10)
        self.assertEqual(self.output().count(said), 1, self.output())

    def test_the_cap_is_named_where_the_kernel_ends_the_supervisor_itself(self):
        # the supervisor asks to be the first the kernel ends, so that it says nothing. No other process is large enough to outweigh that
        done = self.lease(f'{self.leave}echo 1000 > "/proc/$PASS_SCOPE_MAIN/oom_score_adj"\n{"".join([takes(40) + " &\n"] * 8)}sleep 300\n', mib=200)
        self.assertEqual(done.wait(60), -signal.SIGKILL, self.output())
        self.assert_the_cap_is_said_once()
        self.assert_nothing_is_left()

    def test_a_copy_over_only_its_own_limit_leaves_the_pass_going(self):
        done = self.lease(f'{self.copy("one", takes(100, "pass"), 50)}\necho $? > "{self.home}/copy"\nsleep 1; exit 7\n')
        self.assertEqual(done.wait(60), 7, self.output())
        self.assertNotEqual(self.held('copy'), '0', self.output())
        self.assertNotIn('memory cap', self.output())

    def test_the_slice_holds_the_lease_and_the_scope_ends_with_what_the_caller_ends_with(self):
        unit = f'passtest{os.getpid()}-herdr.service'
        subprocess.run(['systemd-run', '--user', '--quiet', '--collect', f'--unit={unit}', 'sleep', '300'], check=True)
        self.addCleanup(subprocess.run, ['systemctl', '--user', 'stop', unit], capture_output=True, check=False)
        done = self.lease(self.READ_BACK.format(home=self.home) + self.leave + f'touch "{self.home}/ready"; sleep 300\n', properties=['-p', f'PartOf={unit}'])
        self.wait_for('pass', lambda: os.path.exists(os.path.join(self.home, 'ready')))
        self.assertEqual((self.held('slice.memory.max'), self.held('slice.memory.swap.max'), self.held('scope.memory.max'), self.held('partof')), (str(300 * MIB), '0', 'max', unit))
        self.assertEqual(self.held('weight'), '300')
        self.assertRegex(os.path.basename(self.held('slice')), rf'^passtest{os.getpid()}-foresay\d+\.slice$')
        subprocess.run(['systemctl', '--user', 'stop', unit], check=True)
        done.wait(30)
        self.assert_nothing_is_left()

    def test_a_lease_that_is_raised_raises_the_passs_limit_and_one_that_is_lowered_does_not(self):
        done = self.lease(self.READ_BACK.format(home=self.home) + f'touch "{self.home}/ready"; sleep 300\n')
        self.wait_for('pass', lambda: os.path.exists(os.path.join(self.home, 'ready')))
        limit = os.path.join(self.held('slice'), 'memory.max')
        scope = os.path.basename(self.held('lease'))
        def set_lease(mib): subprocess.run(['systemctl', '--user', 'set-property', '--runtime', scope, f'MemoryMax={mib * MIB}'], check=True)
        set_lease(400)
        self.wait_for('the raised limit', lambda: read(limit).strip() == str(400 * MIB), 15)
        set_lease(250)
        time.sleep(pass_scope.LEASE_POLL_SECONDS + 1)
        self.assertEqual(read(limit).strip(), str(400 * MIB), self.output())
        done.terminate()
        self.assertEqual(done.wait(30), 143, self.output())

    def test_what_holds_the_callers_scope_holds_no_lock_and_ends_with_the_pass(self):
        lock = os.path.join(self.home, 'reading.lock')
        done = self.lease(f'touch "{self.home}/ready"; sleep 300\n', before=f'exec 9>> "{lock}"')
        self.wait_for('pass', lambda: os.path.exists(os.path.join(self.home, 'ready')))
        group = self.held('lease')
        def holders(): return [int(p) for p in lines(os.path.join(group, 'cgroup.procs'))]
        holds = lambda pid: any(os.path.realpath(f'/proc/{pid}/fd/{fd}') == lock for fd in os.listdir(f'/proc/{pid}/fd'))
        self.wait_for('one process in the caller\'s scope, which holds no lock', lambda: len(holders()) == 1 and not holds(holders()[0]), 10)
        done.terminate()
        self.assertEqual(done.wait(30), 143, self.output())
        self.wait_for('end of the caller\'s scope', lambda: not os.path.exists(group), 10)

    def make_slice(self, name):
        for words in (['set-property', '--runtime', name, 'MemoryMax=1G'], ['start', name]): subprocess.run(['systemctl', '--user', *words], check=True)

    def slices(self):
        return {name for _, names, _ in os.walk(pass_scope.CGROUPS) for name in names if name.startswith(self.parent.removesuffix('.slice') + '-') and name.endswith('.slice')}

    def test_a_start_removes_the_empty_slices_of_passes_that_are_over_and_no_other(self):
        ended = [subprocess.Popen(['true']) for _ in range(2)]
        for process in ended: process.wait()
        before = self.parent.removesuffix('.slice')
        over, busy = (f'{before}-foresay{process.pid}.slice' for process in ended)
        living, other = f'{before}-foresay{os.getpid()}.slice', f'{before}-other{ended[0].pid}.slice'
        for name in (over, busy, living, other): self.make_slice(name)
        inside = subprocess.Popen([*IN_A_SCOPE, f'--slice={busy}', 'sleep', '300'], start_new_session=True)
        self.addCleanup(inside.wait); self.addCleanup(inside.kill)
        self.wait_for('the process in the slice', lambda: os.path.basename(os.path.dirname(pass_scope.group_of(inside.pid))) == busy)
        done = self.lease(f'echo /sys/fs/cgroup$(cut -d: -f3 /proc/self/cgroup) > "{self.home}/own"\n')
        self.assertEqual(done.wait(30), 0, self.output())
        own = os.path.basename(os.path.dirname(self.held('own')))
        self.assertEqual(self.slices() - {own}, {busy, living, other}, self.output())

    def start_arguments(self, mib, env=None):
        """The words `systemd-run` was asked for by a pass started as `lease` starts one."""
        asked = os.path.join(self.home, 'asked')
        write(os.path.join(self.home, 'bin', 'systemd-run'), f'#!/bin/sh\nprintf "%s\\n" "$*" >> "{asked}"\nexec "{shutil.which("systemd-run")}" "$@"\n', 0o755)
        done = self.lease('true\n', mib=mib, env={**(env or {}), 'STANDINS': f'{self.home}/bin'}, before='PATH="$STANDINS:$PATH"')
        self.assertEqual(done.wait(30), 0, self.output())
        return read(asked).splitlines()[-1]

    def test_without_a_lease_or_a_limit_the_arguments_are_as_before(self):
        for name, mib, env in (('a limit and no lease', 300, {'ATOMAUT_BUDGET_MEMORY': ''}), ('a lease and no limit', None, {})):
            with self.subTest(name):
                if os.path.exists(os.path.join(self.home, 'asked')): os.remove(os.path.join(self.home, 'asked'))
                asked = self.start_arguments(mib, env)
                self.assertTrue(asked.startswith('--user --scope --quiet --collect --slice-inherit python3 '), asked)
                self.assertNotIn('--lease', asked)

    def test_a_limit_that_cannot_be_set_ends_the_start(self):
        write(os.path.join(self.home, 'bin', 'systemctl'), '#!/bin/sh\necho refused >&2; exit 1\n', 0o755)
        done = self.lease(f'touch "{self.home}/ran"\n', env={'STANDINS': f'{self.home}/bin'}, before='PATH="$STANDINS:$PATH"')
        self.assertEqual(done.wait(30), 1, self.output())
        self.assertIn('not started: a pass inside a lease is held to its limit, and that could not be set: systemctl --user set-property', self.output())
        self.assertFalse(os.path.exists(os.path.join(self.home, 'ran')))


class LeaseSlice(unittest.TestCase):
    """What is asked of systemd for a pass inside a lease, over made-up groups and a stand-in `systemctl`: no scope is made."""
    SLICE = '/user.slice/user@1000.service/app.slice/app-runs.slice'
    SCOPE = SLICE + '/lease.scope'

    def setUp(self):
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup)
        self.cgroups, self.proc = os.path.join(folder.name, 'cgroup'), os.path.join(folder.name, 'proc')
        self.asked, self.part_of = [], 'one.service two.service'
        for name, value in (('CGROUPS', self.cgroups), ('PROC', self.proc), ('systemctl', self.systemctl)):
            patch = mock.patch.object(pass_scope, name, value); patch.start(); self.addCleanup(patch.stop)
        write(os.path.join(self.proc, 'self', 'cgroup'), f'0::{self.SCOPE}\n')
        self.group(self.SCOPE, **{'memory.max': '1000', 'memory.swap.max': '0'})

    def systemctl(self, *words):
        self.asked.append(words)
        return self.part_of if words[0] == 'show' else ''

    def group(self, name, **files):
        for file, text in files.items(): write(os.path.join(self.cgroups + name, file), text + '\n')
        return self.cgroups + name

    def made(self, **env): return pass_scope.lease_slice(7, {'ATOMAUT_BUDGET_MEMORY': '1', **env})

    def test_the_slice_and_what_ends_it_are_asked_for(self):
        self.assertEqual(self.made(ATOMAUT_BUDGET_JOBS='2'), (self.cgroups + self.SCOPE, ['--slice=app-runs-foresay7.slice', '-p', 'PartOf=one.service', '-p', 'PartOf=two.service']))
        self.assertEqual(self.asked, [('set-property', '--runtime', 'app-runs-foresay7.slice', 'MemoryMax=1000', 'MemorySwapMax=0', 'CPUWeight=200'), ('show', '-p', 'PartOf', '--value', 'lease.scope')])

    def test_a_lease_with_swap_without_jobs_and_one_with_very_many(self):
        self.group(self.SCOPE, **{'memory.swap.max': 'max'})
        self.made(); self.made(ATOMAUT_BUDGET_JOBS='500')
        self.assertEqual([words[-2:] for words in self.asked if words[0] == 'set-property'], [('MemorySwapMax=infinity', 'CPUWeight=100'), ('MemorySwapMax=infinity', 'CPUWeight=10000')])

    def test_a_caller_with_no_limit_or_no_memory_controller_gets_no_slice(self):
        self.assertIsNone(pass_scope.lease_slice(7, {}))
        self.group(self.SCOPE, **{'memory.max': 'max'})
        self.assertIsNone(self.made())
        os.remove(os.path.join(self.cgroups + self.SCOPE, 'memory.max'))
        self.assertIsNone(self.made())
        self.assertEqual(self.asked, [])

    def test_a_slice_is_named_below_the_one_that_holds_the_caller(self):
        top = '/user.slice/user@1000.service'
        self.assertEqual(pass_scope.slice_holding(self.SCOPE + '/commands'), (self.SLICE, 'app-runs-foresay'))
        self.assertEqual(pass_scope.slice_holding(top + '/init.scope'), (top, 'foresay'))

    def test_a_slice_that_will_not_go_does_not_hold_the_pass_up(self):
        self.group(self.SLICE + '/app-runs-foresay99.slice', **{'cgroup.events': 'populated 0'})
        def refuse(*words):
            if words[0] == 'stop': raise OSError('refused')
            return ''
        with mock.patch.object(pass_scope, 'systemctl', refuse), mock.patch('sys.stderr') as said:
            self.assertIsNotNone(self.made())
        self.assertIn('the slice of an ended pass is left: refused', ''.join(call.args[0] for call in said.write.call_args_list))

    def lease(self, limit='1000'):
        inside = self.SLICE + '/app-runs-foresay7.slice'
        self.group(inside, **{'memory.max': limit, 'memory.events.local': 'low 0\noom 2\noom_kill 0'})
        return pass_scope.Lease(self.cgroups + self.SCOPE, self.cgroups + inside + '/run-x.scope')

    def test_a_slice_with_no_limit_is_not_started_in(self):
        with self.assertRaisesRegex(SystemExit, 'has no limit'): self.lease('max')

    def test_only_a_rise_of_the_slices_own_count_reaches_the_lease(self):
        lease = self.lease()
        self.assertFalse(lease.reached())
        self.group(self.SLICE + '/app-runs-foresay7.slice', **{'memory.events.local': 'low 0\noom 3\noom_kill 0'})
        self.assertTrue(lease.reached())

    def test_a_callers_group_that_is_gone_or_unlimited_changes_nothing_and_a_refused_raise_is_said(self):
        for theirs in ('max', None):
            lease = self.lease()
            if theirs: self.group(self.SCOPE, **{'memory.max': theirs})
            else: os.remove(os.path.join(self.cgroups + self.SCOPE, 'memory.max'))
            lease.follow()
        self.assertEqual(self.asked, [])
        self.group(self.SCOPE, **{'memory.max': '2000'})
        with mock.patch.object(pass_scope, 'systemctl', side_effect=OSError('refused')), mock.patch('sys.stderr') as said: self.lease().follow()
        self.assertIn('was not raised: refused', ''.join(call.args[0] for call in said.write.call_args_list))

    def held_until_the_end(self, ooms_at_the_end):
        """What `hold` says of a pass that has ended, whose slice had counted 2 as it started."""
        inside = self.SLICE + '/app-runs-foresay7.slice'
        counts = iter([2, ooms_at_the_end])
        self.group(inside, **{'memory.max': str(3 * 1024 ** 3)})
        with mock.patch.object(pass_scope, 'ooms', lambda folder: next(counts)), mock.patch.object(pass_scope.os, 'pidfd_open', side_effect=ProcessLookupError), mock.patch('sys.stderr') as said:
            self.assertEqual(pass_scope.hold(7, self.cgroups + self.SCOPE), 0)
        return ''.join(call.args[0] for call in said.write.call_args_list)

    def test_what_stays_outside_the_slice_names_the_cap_only_where_it_was_reached(self):
        self.assertIn('the memory cap of its lease, 3.0 GB (app-runs-foresay7.slice)', self.held_until_the_end(3))
        self.assertEqual(self.held_until_the_end(2), '')

    def test_a_slice_that_is_not_there_has_reached_no_limit(self):
        self.assertEqual(pass_scope.ooms(self.cgroups + self.SLICE + '/app-runs-foresay8.slice'), 0)

    def test_systemctl_is_asked_without_a_disabled_session_bus(self):
        mock.patch.stopall()
        for bus, kept in (('disabled:', None), ('unix:path=/a', 'unix:path=/a')):
            with mock.patch.dict(os.environ, {'DBUS_SESSION_BUS_ADDRESS': bus}), mock.patch.object(pass_scope.subprocess, 'run', return_value=subprocess.CompletedProcess([], 0, ' x\n', '')) as ran:
                self.assertEqual(pass_scope.systemctl('show'), 'x')
            self.assertEqual(ran.call_args.kwargs['env'].get('DBUS_SESSION_BUS_ADDRESS'), kept)


class Promote(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup)
        self.source, self.target = os.path.join(folder.name, 'from'), os.path.join(folder.name, 'to')

    def test_what_the_pass_wrote_replaces_its_like_and_every_other_file_stays(self):
        write(os.path.join(self.source, 'bars.txt'), 'new'); write(os.path.join(self.source, 'held-out', '160', 'misses.json'), 'new')
        write(os.path.join(self.target, 'bars.txt'), 'old'); write(os.path.join(self.target, 'held-out', '160', 'misses.json'), 'old')
        write(os.path.join(self.target, 'held-out', '160', 'by-hand.md'), 'mine'); write(os.path.join(self.target, 'rule.md'), 'mine')
        pass_scope.promote(self.source, self.target, ['bars.txt'])
        got = {os.path.relpath(os.path.join(f, n), self.target): read(os.path.join(f, n)) for f, _, names in os.walk(self.target) for n in names}
        self.assertEqual(got, {'bars.txt': 'new', 'held-out/160/misses.json': 'new', 'held-out/160/by-hand.md': 'mine', 'rule.md': 'mine'})
        self.assertFalse(os.path.exists(self.source))

    def test_a_move_that_stops_part_way_leaves_no_marker(self):
        for name in ('a', 'b', 'pass.json'): write(os.path.join(self.source, name), 'new')
        write(os.path.join(self.target, 'pass.json'), 'old')
        moved, real = [], pass_scope.move_into
        def stops_at_the_second(source, target):
            if moved: raise OSError('stopped')
            moved.append(target); real(source, target)
        pass_scope.move_into = stops_at_the_second
        self.addCleanup(setattr, pass_scope, 'move_into', real)
        with self.assertRaises(OSError): pass_scope.promote(self.source, self.target, ['pass.json'])
        self.assertFalse(os.path.exists(os.path.join(self.target, 'pass.json')))

    def test_the_markers_are_moved_last(self):
        for name in ('z', 'pass.json', 'a'): write(os.path.join(self.source, name), 'new')
        moved, real = [], pass_scope.move_into
        pass_scope.move_into = lambda source, target: (moved.append(os.path.basename(target)), real(source, target))
        self.addCleanup(setattr, pass_scope, 'move_into', real)
        pass_scope.promote(self.source, self.target, ['pass.json'])
        self.assertEqual(moved[-1], 'pass.json')

    def test_a_folder_that_is_replaced_keeps_nothing_of_the_earlier_one(self):
        write(os.path.join(self.source, 'replayed', 'new'), 'new')
        for name in ('replayed/only.txt', 'only/before', 'rule.md'): write(os.path.join(self.target, name), 'old')
        pass_scope.promote(self.source, self.target, ['pass.json'], ['replayed', 'only'])
        got = sorted(os.path.relpath(os.path.join(f, n), self.target) for f, _, names in os.walk(self.target) for n in names)
        self.assertEqual(got, ['replayed/new', 'rule.md'])
        self.assertFalse(os.path.exists(os.path.join(self.target, 'only')))
    def test_a_signal_does_not_stop_the_command_part_way(self):
        for name in ('a', 'b', 'pass.json'): write(os.path.join(self.source, name), 'new')
        real = pass_scope.move_into
        def signalled(source, target): os.kill(os.getpid(), signal.SIGTERM); real(source, target)
        for sig in (signal.SIGINT, signal.SIGTERM, signal.SIGHUP): self.addCleanup(signal.signal, sig, signal.getsignal(sig))
        signal.signal(signal.SIGTERM, lambda *_: sys.exit('stopped'))
        with mock.patch.object(pass_scope, 'move_into', signalled): pass_scope.main(['promote', self.source, self.target, '--last', 'pass.json'])
        self.assertEqual(sorted(os.listdir(self.target)), ['a', 'b', 'pass.json'])

    def test_a_copy_that_does_not_end_is_never_under_the_files_name(self):
        write(os.path.join(self.source, 'bars.txt'), 'the whole of it')
        def half(source, target): write(target, 'the'); raise OSError('no space left')
        with mock.patch.object(pass_scope.shutil, 'move', half), self.assertRaises(OSError): pass_scope.promote(self.source, self.target, ['bars.txt'])
        self.assertFalse(os.path.exists(os.path.join(self.target, 'bars.txt')))


EXAM = os.path.join(HERE, 'production_exam.sh')
GIB_KB = 1024 ** 2
# the report of the pages of CORPUS_PAGES, as the corpus project names its tests
REPORTER = '''import json, os
pages = json.load(open(os.environ['CORPUS_PAGES']))['sample']
json.dump({'config': {'version': '1.66.0'}, 'suites': [{'specs': [{'title': 'keyboard walk of ' + p['address']} for p in pages]}]}, open('test-results/report.json', 'w'))
'''
RUN = {'workers': [{'startup': {'chromium': '160'}}], 'tests': 1, 'flags': 0, 'lostEvents': 0, 'recordsOutsideAnyTest': 0, 'wallMs': 1, 'drainMs': 1, 'failures': []}


class Exam(Scoped):
    """`production_exam.sh`, started as a person starts it, over a stand-in project whose `npx` leaves a detached server and then waits, or writes a reading."""
    def setUp(self):
        super().setUp()
        self.exam, self.bin = os.path.join(self.home, 'exam'), os.path.join(self.home, 'bin')
        os.makedirs(os.path.join(self.exam, 'projects', '160', 'node_modules', '@playwright'))
        write_json(os.path.join(self.exam, 'frozen-pages-real.json'), {'sample': [{'url': f'http://10.1.2.3:{18100 + n}/', 'address': f'http://10.1.2.3:{18100 + n}/'} for n in range(6)]})
        write_json(os.path.join(self.exam, 'serve.json'), {'bind': '10.1.2.3'})
        self.results = os.path.join(self.home, 'results')
        write_json(os.path.join(self.results, 'frozen-pages.json'), {'sample': [{'address': f'http://capture-host:{18100 + n}/'} for n in range(6)]})
        write(os.path.join(self.home, 'meminfo'), f'MemTotal: {64 * GIB_KB} kB\nMemAvailable: {20 * GIB_KB} kB\n')
        self.reading = os.path.join(self.exam, 'readings', 'frozen', '160')
        self.stand_in('npx', self.leave + f'touch "{self.home}/ready"\nsleep 300\n')

    def stand_in(self, name, body): write(os.path.join(self.bin, name), '#!/bin/sh\n' + body, 0o755)

    def npx_reads(self):
        write(os.path.join(self.home, 'reporter.py'), REPORTER); write_json(os.path.join(self.home, 'run.json'), RUN)
        self.stand_in('npx', self.leave + f'mkdir -p test-results/announcement-emulator\n"{sys.executable}" "{self.home}/reporter.py"; cp "{self.home}/run.json" test-results/announcement-emulator/\n')

    def script(self, *args, **env):
        # the host's own `atomaut` is never asked, and nothing of a lease or a turn the tests themselves run in is inherited
        without_atomaut = os.pathsep.join(d for d in os.environ['PATH'].split(os.pathsep) if not os.path.exists(os.path.join(d, 'atomaut')))
        inherited = {name: '' for name in (*reading_turn.IN_A_LEASE, reading_turn.STARTED, reading_turn.PLACE)}
        base = {**inherited, 'HOME': self.home, 'FROZEN_HOME': self.exam, 'EXAM': 'production-exam-3', 'EXAM_RESULTS': self.results, 'DEV_LOOP_BUILDS': '160=1', 'MEMINFO': os.path.join(self.home, 'meminfo'), 'SHARDS': '1',
                'PATH': f'{self.bin}:{without_atomaut}', 'PASS_SCOPE_MAIN': ''}
        return self.start(['sh', EXAM, *args], {**base, **env})

    def stop_a_reading(self, **env):
        for sig, status in ENDINGS[:2]:
            with self.subTest(sig.name):
                for path in (os.path.join(self.home, 'ready'), self.pids, self.scopes):
                    if os.path.exists(path): os.remove(path)
                done = self.script('read', 'frozen', '160', **env)
                self.wait_for('reading', lambda: os.path.exists(os.path.join(self.home, 'ready')))
                done.send_signal(sig)
                self.assertEqual(done.wait(30), status, self.output())
                self.assert_nothing_is_left()
                self.assertFalse(os.path.exists(self.reading))
                self.assert_the_lock_is_free()

    def test_a_reading_in_batches_that_is_killed_leaves_no_process_and_no_reading(self):
        self.stop_a_reading()

    def test_a_reading_in_shards_that_is_killed_under_its_lease_leaves_no_process_either(self):
        # as `atomaut budget run` does in a run: the command in a scope of its own, and this process waiting on it. The scope is named, so that the pass's own does not take the same name from the same PID
        self.stand_in('atomaut', f'while [ "$1" != -- ]; do shift; done; shift\n{" ".join(IN_A_SCOPE)} --unit=a11-1177-stand-in-$$ "$@"\n')
        self.stop_a_reading(SHARDS='2')

    def test_a_reading_that_ends_well_is_in_place_and_leaves_no_process(self):
        self.npx_reads()
        done = self.script('read', 'frozen', '160')
        self.assertEqual(done.wait(60), 0, self.output())
        self.assertEqual(sorted(os.listdir(self.reading)), ['repeated.json', 'report.json', 'run.json', 'served.json', 'times.json'])
        self.assertIn('keyboard walk of http://capture-host:18105/', read(os.path.join(self.reading, 'report.json')))
        self.assert_nothing_is_left()
        self.assert_the_lock_is_free()

    def stand_in_scoring(self, keep):
        """A `python3` that does none of the scoring's work but leaves the files its steps look for. `keep` is what `production_exam.py keep` does, its out folder in $4."""
        write_json(os.path.join(self.reading, 'report.json'), {})
        self.stand_in('python3', f'''case "$1" in */pass_scope.py|-c) exec "{sys.executable}" "$@" ;; esac
case "$*" in
  *"production_exam.py leave-out "*|*"frozen_pages.py refuse-address "*) exec "{sys.executable}" "$@" ;;
  *"production_exam.py sides "*) mkdir -p "$5/frozen/round" ;;
  *measure.py*) while [ "$1" != --out ]; do shift; done; mkdir -p "$2"; echo "all channels" > "$2/agreement.txt" ;;
  *"production_exam.py keep "*) {keep} ;;
  *"strict_agreement.py exam "*) shift; echo "$@" > "{self.home}/strict" ;;
  -I*) exit 1 ;;
esac
''')

    def score(self):
        out = os.path.join(self.home, 'out')
        write(os.path.join(out, 'bars.txt'), 'an earlier score'); write(os.path.join(out, 'by-hand.md'), 'mine')
        return out, self.script('score', write_json(os.path.join(self.home, 'frozen-pages.json'), {}), out)

    def test_a_score_that_ends_well_is_in_place_and_a_file_written_by_hand_is_untouched(self):
        self.stand_in_scoring(self.leave + 'echo new > "$4/bars.txt"; echo new > "$4/pages.md"')
        out, done = self.score()
        self.assertEqual(done.wait(60), 0, self.output())
        self.assertEqual({n: read(os.path.join(out, n)).strip() for n in os.listdir(out)}, {'bars.txt': 'new', 'pages.md': 'new', 'by-hand.md': 'mine'})
        said = read(os.path.join(self.home, 'strict')).split()      # A11-1299: of the scored sides, into the folder that is moved in
        self.assertEqual((said[0], said[1], said[-2:]), ('exam', os.path.join(self.exam, 'score'), ['production-exam-3', 'frozen']))
        self.assert_nothing_is_left()

    def test_a_score_takes_no_file_with_an_address_out_of_the_host_and_keeps_no_older_one(self):
        self.stand_in_scoring(self.leave + 'echo new > "$4/bars.txt"; echo "your address is 192.0.2.1" > "$4/misses.json"')
        write(os.path.join(self.home, 'out', 'misses.json'), 'an earlier score')
        out, done = self.score()
        self.assertEqual(done.wait(60), 0, self.output())
        self.assertEqual({n: read(os.path.join(out, n)).strip() for n in os.listdir(out)}, {'bars.txt': 'new', 'by-hand.md': 'mine'})
        self.assertIn('left out of the results: misses.json', self.output())
        self.assert_nothing_is_left()

    def test_a_score_whose_results_hold_the_servers_own_address_stops_and_moves_nothing_in(self):
        self.stand_in_scoring(self.leave + 'echo new > "$4/bars.txt"; echo "served from 10.1.2.3" > "$4/misses.json"')
        out, done = self.score()
        self.assertEqual(done.wait(60), 1, self.output())
        self.assertIn("these hold the server's address", self.output())
        self.assertEqual({n: read(os.path.join(out, n)) for n in os.listdir(out)}, {'bars.txt': 'an earlier score', 'by-hand.md': 'mine'})

    def test_a_score_that_is_killed_leaves_the_results_as_they_were(self):
        for sig, status in ENDINGS[:2]:
            with self.subTest(sig.name):
                for path in (os.path.join(self.home, 'ready'), self.pids, self.scopes):
                    if os.path.exists(path): os.remove(path)
                self.stand_in_scoring(self.leave + f'echo half > "$4/bars.txt"; touch "{self.home}/ready"; sleep 300')
                out, done = self.score()
                self.wait_for('score', lambda: os.path.exists(os.path.join(self.home, 'ready')))
                done.send_signal(sig)
                self.assertEqual(done.wait(30), status, self.output())
                self.assert_nothing_is_left()
                self.assertEqual({n: read(os.path.join(out, n)) for n in os.listdir(out)}, {'bars.txt': 'an earlier score', 'by-hand.md': 'mine'})

    def test_a_build_that_is_killed_leaves_nothing_and_its_projects_are_not_read(self):
        self.stand_in('sh', f'case "$1" in */bundle/build.sh)\n{self.leave}touch "{self.home}/ready"; sleep 300 ;;\nesac\nexec /bin/sh "$@"\n')
        done = self.script('build')
        self.wait_for('build', lambda: os.path.exists(os.path.join(self.home, 'ready')))
        done.kill()
        self.assertEqual(done.wait(30), -9, self.output())
        self.assert_nothing_is_left()
        self.assertNotEqual(self.script('read', 'frozen', '160').wait(30), 0)
        self.assertIn('the last build was stopped part way', self.output())


# the choice of the pages and their scoring, which leaves the files a few pages' replay leaves and names the readings where `--final` says they will be
ONLY_PAGES = '''import json, os, sys
if sys.argv[1] == 'select': print(sys.argv[2])
else:
    out, final = sys.argv[2], sys.argv[sys.argv.index('--final') + 1]
    with open(os.path.join(out, 'only-pages.txt'), 'w') as f: f.write(os.path.join(final, 'replayed'))
    with open(os.path.join(out, 'pass.json'), 'w') as f: json.dump({'only': '1'}, f)
'''


class Replay(Scoped):
    """`replay_pass.sh` over stand-ins for the replay and the scoring, in a folder of its own: the script, its scope and `replay_pass.py finish` are the tree's."""
    def setUp(self):
        super().setUp()
        tree, self.bin = os.path.join(self.home, 'middleware'), os.path.join(self.home, 'bin')
        self.folder, self.out = os.path.join(tree, 'agreement'), os.path.join(self.home, 'out')
        os.makedirs(self.folder)
        for name in ('replay_pass.sh', 'pass_scope.sh', 'pass_scope.py'): shutil.copy(os.path.join(HERE, name), self.folder)
        write(os.path.join(self.folder, 'only_pages.py'), ONLY_PAGES)
        write(os.path.join(tree, 'results', 'dev-loop', 'rounds.txt'), '')
        write(os.path.join(self.folder, 'units', 'units.sh'), f'echo "$@" > "{self.home}/units"\n')
        # the scoring: dev_loop.sh in the scope it is called in
        write(os.path.join(self.folder, 'dev_loop.sh'), '[ "$1" = --in-scope ] || exit 9\nmkdir -p "$2/scored"; echo new > "$2/dev-figure.json"; echo new > "$2/dev-figure.txt"; echo new > "$2/scored/units"\n'
              f'echo \'{{"wallSeconds": 1}}\' > "$2/pass.json"; cut -d: -f3 /proc/self/cgroup >> "{self.scopes}"; cat "/sys/fs/cgroup$(cut -d: -f3 /proc/self/cgroup)/memory.high" > "{self.home}/high"\n')
        self.recordings = os.path.join(self.home, 'readings')
        write_json(os.path.join(self.recordings, 'recordings.json'), {'version': 1, 'bind': '', 'commit': 'abc', 'builds': {}})
        write(os.path.join(self.home, 'meminfo'), f'MemTotal: {64 * GIB_KB} kB\nMemAvailable: {20 * GIB_KB} kB\n')
        write(os.path.join(self.out, 'pass.json'), 'an earlier pass'); write(os.path.join(self.out, 'by-hand.md'), 'mine')

    def replay(self, replaying, form=('--full', 'after a batch'), budgeted=True):
        write(os.path.join(self.bin, 'python3'), f'''#!/bin/sh
case "$1" in
  */pass_scope.py|*/only_pages.py|-c) exec "{sys.executable}" "$@" ;;
  */replay_pass.py) case "$2" in
      replay) mkdir -p "$4/replayed"; echo half > "$4/replayed/report"; {self.leave}{replaying} ;;
      only-recorded) echo 1 ;;
      still-held) echo "$4" ;;
      finish) shift; exec "{sys.executable}" "{HERE}/replay_pass.py" "$@" ;;
    esac ;;
esac
''', 0o755)
        env = {'HOME': self.home, 'DEV_LOOP_HOME': self.home, 'ATOMAUT_BUDGET_JOBS': '2' if budgeted else '', 'AGENT_ORG_BUDGET_JOBS': '', 'REPLAY_PASS_BUDGETED': '', 'MEMINFO': os.path.join(self.home, 'meminfo'), 'PATH': f'{self.bin}:{os.environ["PATH"]}'}
        return self.start(['sh', os.path.join(self.folder, 'replay_pass.sh'), self.out, *form, '--recordings', self.recordings], env)

    def files_of_out(self): return {os.path.relpath(os.path.join(f, n), self.out): read(os.path.join(f, n)) for f, _, names in os.walk(self.out) for n in names}

    def assert_in_place(self):
        self.assertEqual(json.loads(read(os.path.join(self.out, 'pass.json')))['readings'], os.path.join(self.out, 'replayed'))
        self.assertEqual(read(os.path.join(self.out, 'by-hand.md')), 'mine')
        self.assertFalse(os.path.exists(self.out + '.unfinished'))
        self.assertEqual([name for name, text in self.files_of_out().items() if '.unfinished' in text], [])
        self.assert_nothing_is_left()

    def test_a_whole_replay_that_ends_well_is_in_place_names_the_final_folder_and_leaves_no_process(self):
        write(os.path.join(self.out, 'replayed', 'only.txt'), 'of an earlier --only run'); write(os.path.join(self.out, 'only-pages.txt'), 'of an earlier --only run')
        done = self.replay(':')
        self.assertEqual(done.wait(60), 0, self.output())
        self.assert_in_place()
        self.assertEqual(json.loads(read(os.path.join(self.out, 'pass.json')))['full'], 'after a batch')
        self.assertFalse(os.path.exists(os.path.join(self.out, 'replayed', 'only.txt')))
        self.assertFalse(os.path.exists(os.path.join(self.out, 'only-pages.txt')))
        self.assertEqual(read(os.path.join(self.home, 'units')).split(), ['build', self.out, os.path.join(self.out, 'replayed')])
        self.assertEqual(read(os.path.join(self.home, 'high')).strip(), str(12 * 1024 ** 3))      # the pass's scope is slowed at what was free less 8 GB

    def test_a_replay_of_a_few_pages_that_ends_well_is_in_place_and_leaves_no_process(self):
        done = self.replay(':', ('--only', '1'))
        self.assertEqual(done.wait(60), 0, self.output())
        self.assert_in_place()
        self.assertEqual(read(os.path.join(self.out, 'only-pages.txt')).strip(), os.path.join(self.out, 'replayed'))
        self.assertFalse(os.path.exists(os.path.join(self.home, 'units')))

    def test_a_kill_of_the_budget_tool_the_script_put_itself_under_ends_the_pass(self):
        # as `atomaut budget run` does: the command as a child of the process the caller holds, with its jobs said
        write(os.path.join(self.bin, 'atomaut'), '#!/bin/sh\nwhile [ "$1" != -- ]; do shift; done; shift\nATOMAUT_BUDGET_JOBS=2 "$@" &\nwait $!\n', 0o755)
        done = self.replay(f'touch "{self.home}/ready"; sleep 300', budgeted=False)
        self.wait_for('replay', lambda: os.path.exists(os.path.join(self.home, 'ready')))
        done.kill()
        self.assertEqual(done.wait(30), -9, self.output())
        self.assert_nothing_is_left()
        self.assertEqual(self.files_of_out(), {'pass.json': 'an earlier pass', 'by-hand.md': 'mine'})

    def test_a_replay_that_is_killed_leaves_no_process_and_the_results_as_they_were(self):
        for form in (('--full', 'after a batch'), ('--only', '1')):
            for sig, status in ENDINGS[:2]:
                with self.subTest(sig.name, form=form[0]):
                    for path in (os.path.join(self.home, 'ready'), self.pids, self.scopes):
                        if os.path.exists(path): os.remove(path)
                    done = self.replay(f'touch "{self.home}/ready"; sleep 300', form)
                    self.wait_for('replay', lambda: os.path.exists(os.path.join(self.home, 'ready')))
                    done.send_signal(sig)
                    self.assertEqual(done.wait(30), status, self.output())
                    self.assert_nothing_is_left()
                    self.assertEqual(self.files_of_out(), {'pass.json': 'an earlier pass', 'by-hand.md': 'mine'})


if __name__ == '__main__': unittest.main()
