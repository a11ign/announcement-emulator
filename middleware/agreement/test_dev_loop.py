"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_dev_loop.py'   (from the repository root)"""
import contextlib, fcntl, io, json, os, shutil, subprocess, sys, tempfile, unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import quiet_monitoring  # noqa: E402,F401
from without_host_records import setUpModule, tearDownModule      # noqa: E402,F401  (unittest calls them)
import dev_loop as dl
import held_ports
import reading_turn

SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dev_loop.sh')
BUDGET = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'budget.sh')

A, B = '160.0.8195.19', '159.0.8154.6'


def write_fake(directory, name, body):
    path = os.path.join(directory, name)
    with open(path, 'w') as f: f.write('#!/bin/sh\n' + body + '\n')
    os.chmod(path, 0o755)


GIB = 1024 ** 3


def path_without_atomaut():
    """The host's own `atomaut` is never asked by a test: where a test wants one, it writes its own."""
    return os.pathsep.join(d for d in os.environ['PATH'].split(os.pathsep) if not os.path.exists(os.path.join(d, 'atomaut')))


def kernel_says(directory, high=str(12 * GIB), max='max', killed=0, total=30, available=22):
    """An environment in which the run's control group and the host's memory (in GiB) read as given: a `cat` that answers for their files, first on the PATH."""
    write_fake(directory, 'cat', f'case "$1" in */memory.high) echo {high} ;; */memory.max) echo {max} ;; */memory.events) printf "oom 9\\noom_kill {killed}\\n" ;; '
               f'*) exec /bin/cat "$@" ;; esac')
    meminfo = os.path.join(directory, 'meminfo')
    with open(meminfo, 'w') as f: f.write(f'MemTotal: {total * 1024 ** 2} kB\nMemAvailable: {available * 1024 ** 2} kB\n')
    inherited = {k: v for k, v in os.environ.items() if not k.startswith('ATOMAUT_') and k not in ('SHARDS', 'WORKERS')}      # A11-786: a suite that runs under `atomaut budget run` must not change the shard count of these passes
    return {**inherited, 'PATH': directory + os.pathsep + path_without_atomaut(), 'HOME': directory, 'DEV_LOOP_HOME': os.path.join(directory, 'home'), 'FROZEN_HOME': os.path.join(directory, 'frozen'), 'MEMINFO': meminfo}


HOW = ['--pass', '1', '--no-build', '--primary-only']
A_PASS = [*HOW, '--full', 'a test']


def write_round(directory, name, addresses):
    folder = os.path.join(directory, name); os.makedirs(folder)
    with open(os.path.join(folder, 'held-out-pages.json'), 'w') as f: json.dump({'sample': [{'url': a, 'address': a, 'order': i} for i, a in enumerate(addresses)]}, f)
    return folder


def bar(build, reading, agreed, units, classes=(), pages=1, differs=None):
    """The shape `round2_records.bars` gives for one reading."""
    return {'build': build, 'reading': reading, 'agreed': agreed, 'units': units, 'pages': pages, 'fleetDiffers': differs,
            'classes': [{'group': g, 'count': n, 'pages': {p: n}} for g, n, p in classes]}


def reading(build, agreed, units, classes=(), name='devtools-linux'):
    return dl.reading_summary(dl.sum_readings([('r', [bar(build, name, agreed, units, classes)])])[(build, name)])


class DevPages(unittest.TestCase):
    def test_the_rounds_pages_are_one_list_in_round_order_each_tagged_with_its_round(self):
        with tempfile.TemporaryDirectory() as d:
            pages = dl.dev_pages([write_round(d, 'agreement-round-2', ['https://a/', 'https://b/']), write_round(d, 'agreement-round-3', ['https://c/'])])
        self.assertEqual([(p['address'], p['round']) for p in pages['sample']], [('https://a/', 'agreement-round-2'), ('https://b/', 'agreement-round-2'), ('https://c/', 'agreement-round-3')])

    def test_a_page_is_given_the_viewport_its_rounds_records_say_and_a_round_with_no_records_gives_none(self):
        with tempfile.TemporaryDirectory() as d:
            recorded, bare = write_round(d, 'frozen-pages', ['https://a/']), write_round(d, 'agreement-round-4', ['https://b/'])
            names, kept = dl.records.names_of('https://a/'), os.path.join(d, 'records')
            os.makedirs(os.path.join(kept, dl.records.PENDING))
            for n in names:
                with open(os.path.join(kept, n), 'w') as f: json.dump({'status': 200, 'capture': {'environment': {'innerWidth': 1920, 'innerHeight': 1009}}}, f)
            with open(os.path.join(kept, dl.records.PENDING, 'fj-20261217T000000Z-abc123.json'), 'w') as f:
                json.dump({'job': 'fj-20261217T000000Z-abc123', 'submittedAt': '2026-12-17T00:00:00Z', 'names': {'https://a/': dict(zip('12', names))}}, f)
            dl.records.pack(kept, recorded)
            pages = dl.dev_pages([recorded, bare])
        self.assertEqual([p.get('viewport') for p in pages['sample']], [{'width': 1920, 'height': 1009}, None])

    def test_the_file_says_in_its_rule_that_these_are_development_figures_on_seen_pages(self):
        with tempfile.TemporaryDirectory() as d: pages = dl.dev_pages([write_round(d, 'agreement-round-2', ['https://a/'])])
        self.assertIn('SEEN pages', pages['rule']); self.assertIn('never the production figure', pages['rule'])

    def test_an_address_in_two_rounds_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            rounds = [write_round(d, 'agreement-round-2', ['https://a/']), write_round(d, 'agreement-round-3', ['https://a/'])]
            with self.assertRaisesRegex(ValueError, 'https://a/ is in agreement-round-2 and in agreement-round-3'): dl.dev_pages(rounds)

    def test_a_round_s_own_pages_are_the_ones_tagged_with_it(self):
        pages = {'sample': [{'address': 'x', 'round': 'one'}, {'address': 'y', 'round': 'two'}]}
        self.assertEqual(dl.pages_of_round(pages, 'two'), {'sample': [{'address': 'y', 'round': 'two'}]})


class FrozenRound(unittest.TestCase):
    def test_a_round_of_saved_pages_lists_the_pages_of_its_frozen_file(self):
        with tempfile.TemporaryDirectory() as d:
            frozen = write_round(d, 'frozen-pages', ['https://live/'])
            with open(os.path.join(frozen, 'frozen-pages.json'), 'w') as f: json.dump({'sample': [{'url': 'http://capture-host:18100/', 'address': 'http://capture-host:18100/'}]}, f)
            live = write_round(d, 'agreement-round-4', ['https://a/'])
            pages = dl.dev_pages([frozen, live])
            self.assertEqual([(p['address'], p['round']) for p in pages['sample']], [('http://capture-host:18100/', 'frozen-pages'), ('https://a/', 'agreement-round-4')])
            self.assertEqual((dl.round_pages_file(frozen), dl.round_pages_file(live)), (os.path.join(frozen, 'frozen-pages.json'), os.path.join(live, 'held-out-pages.json')))


class FrozenServer(unittest.TestCase):
    """A pass whose saved pages cannot be served ends there: a reading of them without their server is no reading."""
    def run_pass(self, **env):
        with tempfile.TemporaryDirectory() as d:
            return subprocess.run(['sh', SCRIPT, '--in-scope', os.path.join(d, 'out'), *A_PASS], capture_output=True, text=True, timeout=120, env={**kernel_says(d), 'WORKERS': '1', **env})

    def test_no_address_to_serve_on_ends_the_pass_before_any_reading(self):
        done = self.run_pass(FROZEN_BIND='')
        self.assertNotEqual(done.returncode, 0)
        self.assertNotIn('reading in', done.stdout)

    def test_a_server_that_does_not_start_ends_the_pass_before_any_reading(self):
        done = self.run_pass(FROZEN_BIND='127.0.0.1')      # there is no snapshot to serve
        self.assertIn('the snapshot server did not start', done.stderr)
        self.assertNotEqual(done.returncode, 0)
        self.assertNotIn('reading in', done.stdout)


class SnapshotHomes(unittest.TestCase):
    """A11-761: a round of the retired exam 4 is served from a snapshot home of its own, named on its line of rounds.txt."""
    def rounds(self, d, text):
        path = os.path.join(d, 'rounds.txt')
        with open(path, 'w') as f: f.write(text)
        return path

    def test_a_line_gives_the_folder_its_snapshots_token_names_and_a_line_without_one_gives_none(self):
        with tempfile.TemporaryDirectory() as d:
            path = self.rounds(d, '# a comment\nresults/frozen-pages-1920x1080-steady\nresults/production-exam-4 snapshots=production-exam-4\nresults/agreement-round-4 secondary\n')
            self.assertEqual([dl.snapshot_home(path, f'/repo/middleware/results/{r}') for r in ('frozen-pages-1920x1080-steady', 'production-exam-4', 'agreement-round-4')], [None, 'production-exam-4', None])

    def test_the_token_may_follow_the_secondary_word(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(dl.snapshot_home(self.rounds(d, 'results/x secondary snapshots=home-x\n'), '/repo/middleware/results/x'), 'home-x')

    def test_a_round_is_not_taken_for_one_whose_name_ends_the_same(self):
        with tempfile.TemporaryDirectory() as d:
            path = self.rounds(d, 'results/exam snapshots=home\n')
            self.assertEqual((dl.snapshot_home(path, '/repo/middleware/results/production-exam'), dl.snapshot_home(path, '/repo/middleware/results/exam')), (None, 'home'))

    def test_a_folder_that_is_a_path_is_refused(self):
        for token in ('snapshots=../x', 'snapshots=a/b/c', 'snapshots=a//b', 'snapshots=/a', 'snapshots=', 'snapshots=..'):
            with tempfile.TemporaryDirectory() as d, self.assertRaises(ValueError, msg=token): dl.snapshot_home(self.rounds(d, f'results/x {token}\n'), '/r/results/x')

    ROUNDS = os.path.join(os.path.dirname(SCRIPT), '..', 'results', 'dev-loop', 'rounds.txt')

    def committed_rounds(self):
        """{round dir: the rest of its line's fields} of the committed rounds.txt."""
        with open(self.ROUNDS, encoding='utf-8') as f: lines = [line.split() for line in f if line.strip() and not line.startswith('#')]
        return {fields[0]: fields[1:] for fields in lines}

    def test_the_committed_primary_rounds_are_the_nvda_2026_3_2_captures_and_each_exam_keeps_its_own_home(self):
        primary = {folder: rest for folder, rest in self.committed_rounds().items() if 'secondary' not in rest}
        self.assertEqual(primary, {      # A11-833: captured again, from the same snapshots
            'results/frozen-pages-1920x1080-nvda-2026-3-2': [],      # served from FROZEN_HOME
            'results/production-exam-4-nvda-2026-3-2': ['snapshots=production-exam-4-a11-765'],
            'results/production-exam-5-nvda-2026-3-2': ['snapshots=production-exam-5'],
        })
        homes = [dl.snapshot_home(self.ROUNDS, f'/repo/middleware/{folder}') for folder in primary]
        self.assertEqual(homes, [None, 'production-exam-4-a11-765', 'production-exam-5'])

    def test_no_folder_that_a_recapture_replaced_is_still_read(self):
        replaced = {'results/frozen-pages-1920x1080-steady', 'results/production-exam-4', 'results/production-exam-4-a11-765', 'results/production-exam-5'}
        self.assertEqual(replaced & set(self.committed_rounds()), set())      # they stay committed


class TwoSnapshotHomes(unittest.TestCase):
    """dev_loop.sh serves the exam's home with a server of the run's own, on the ports its serve.json names, beside the shared server of the dev set, and stops it when the run ends."""
    HOME = 'production-exam-4-a11-765'      # the home the committed rounds.txt names (A11-765)

    def run_pass(self, d, serve_json):
        env = kernel_says(d)
        write_fake(d, 'systemctl', 'echo active')      # the shared server runs, serving FROZEN_HOME: the run reads it as it is
        os.makedirs(os.path.join(d, '.config', 'a11ign'))
        with open(os.path.join(d, '.config', 'a11ign', 'announcement-emulator-frozen-pages.env'), 'w') as f: f.write(f"FROZEN_HOME={env['FROZEN_HOME']}\n")
        home = os.path.join(d, '.local', 'share', 'a11ign', self.HOME); os.makedirs(os.path.join(home, 'snapshots', 'page-000'))
        with open(os.path.join(home, 'snapshots', 'page-000', 'index.json'), 'w') as f: json.dump({'address': 'https://exam.test/', 'path': '/', 'origins': ['https://exam.test'], 'entries': {}}, f)
        if serve_json is not None:
            with open(os.path.join(home, 'serve.json'), 'w') as f: json.dump(serve_json, f)
        done = subprocess.run(['sh', SCRIPT, '--in-scope', os.path.join(d, 'out'), *A_PASS], capture_output=True, text=True, timeout=300, env={**env, 'WORKERS': '1', 'FROZEN_BIND': '127.0.0.1'})
        return done, home

    def test_a_home_with_no_serve_json_ends_the_pass_before_any_reading(self):
        with tempfile.TemporaryDirectory() as d: done, _ = self.run_pass(d, None)
        self.assertNotEqual(done.returncode, 0)
        self.assertIn(f'{self.HOME}/serve.json: the pages of {self.HOME} cannot be served', done.stderr)
        self.assertNotIn('reading in', done.stdout)

    def assert_started(self, done, home, log):
        """The server's log of the pass `done` says it was ready. Where it does not, the server's start failed or was refused (`serve-start` returns only once `ready` is in the log): what the pass and the server said
        of it is in the failure, as the temporary folder that holds it is gone after the test."""
        def words(path):
            if not os.path.exists(path): return '(no such file)'
            with open(path) as f: return f.read()
        started = words(log)
        said = '\n'.join(f'--- {name}\n{words(os.path.join(home, name))}' for name in ('serve.log', 'serve.requests'))
        self.assertIn('ready 1 pages', started, f'the pass ended with {done.returncode}:\n{done.stderr}\n{said}')

    def test_a_server_that_did_not_start_is_told_with_what_the_pass_and_the_server_said(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, 'serve.requests'), 'w') as f: f.write('OSError: address in use')
            with self.assertRaises(AssertionError) as failed:
                self.assert_started(subprocess.CompletedProcess([], 1, stderr='the server did not come up'), d, os.path.join(d, 'none.log'))
        for words in ('the server did not come up', 'OSError: address in use', '(no such file)'): self.assertIn(words, str(failed.exception))

    def test_the_run_starts_a_server_on_the_first_port_of_the_homes_serve_json_and_stops_it_when_it_ends(self):
        import socket, time
        port = held_ports.block(self, 1)
        with tempfile.TemporaryDirectory() as d:
            done, home = self.run_pass(d, {'bind': '127.0.0.1', 'pages': [{'address': 'https://exam.test/', 'port': port, 'path': '/', 'url': f'http://127.0.0.1:{port}/'}]})
            self.assert_started(done, home, os.path.join(d, 'out.unfinished', f'serve-{self.HOME}.log'))      # no page is read, so the pass is not finished
            # the server ends itself once no reading holds the home (A11-947): waited for while the home is still there
            deadline = time.monotonic() + 30
            while os.path.exists(os.path.join(home, 'serve.pid')) and time.monotonic() < deadline: time.sleep(0.2)
            self.assertFalse(os.path.exists(os.path.join(home, 'serve.pid')), 'the run\'s own server is still running')
            with socket.socket() as s: self.assertNotEqual(s.connect_ex(('127.0.0.1', port)), 0)


class OneReadingHeldBack(unittest.TestCase):
    """The ticket's MEMORY LIMIT: readings run at once, and eight workers, filled the agents host's memory and swap until the kernel killed what every session ran in. A hard cap on the run's own scope then
    killed the readings themselves, so the run is slowed at a share of the free memory and never capped."""
    def started(self, d, env):
        """What a run asks systemd-run for, and None where it asks for nothing."""
        asked = os.path.join(d, 'asked')
        write_fake(d, 'systemd-run', f'printf "%s\\n" "$@" > "{asked}"')
        done = subprocess.run(['sh', SCRIPT, 'out', *A_PASS], capture_output=True, text=True, timeout=60, env={**env, 'FROZEN_BIND': ''}, cwd=d)
        if not os.path.exists(asked): return done, None
        with open(asked) as f: return done, f.read().splitlines()

    def test_a_run_that_is_not_held_back_starts_itself_again_in_a_scope_slowed_at_what_is_free_less_the_hosts_8_gb_and_never_capped(self):
        with tempfile.TemporaryDirectory() as d:
            done, args = self.started(d, kernel_says(d, high='max', available=22))
        self.assertEqual(done.returncode, 0, done.stderr)
        supervisor = os.path.join(os.path.dirname(SCRIPT), 'pass_scope.py')
        self.assertEqual(args, ['--user', '--scope', '--quiet', '--collect', '--slice-inherit', '-p', f'MemoryHigh={14 * GIB}', '-p', 'OOMPolicy=continue', 'python3', supervisor, 'run', '--', 'sh', SCRIPT, '--in-scope', 'out', *A_PASS])

    def test_a_host_with_no_room_beside_its_8_gb_is_not_read(self):
        with tempfile.TemporaryDirectory() as d:
            done, args = self.started(d, kernel_says(d, high='max', available=11))
        self.assertEqual((done.returncode, args), (1, None))
        self.assertIn('not read', done.stderr)

    def test_nothing_the_caller_sets_or_inherits_stands_in_for_a_scope_of_the_runs_own(self):
        """A caller already slowed at a share that would do is in a scope that is not the run's; and a variable that says the run is held is not read."""
        for high, maximum in ((str(12 * GIB), 'max'), ('max', 'max'), (str(12 * GIB), str(12 * GIB))):
            with tempfile.TemporaryDirectory() as d:
                done, args = self.started(d, {**kernel_says(d, high=high, max=maximum), 'DEV_LOOP_SCOPED': '1'})
            self.assertIn('--in-scope', args or [], (high, maximum, done.stderr))

    def test_a_scope_with_a_hard_cap_or_less_than_the_hosts_8_gb_left_is_not_read_in(self):
        for high, maximum in ((str(12 * GIB), str(12 * GIB)), (str(23 * GIB), 'max')):
            with tempfile.TemporaryDirectory() as d:
                done = subprocess.run(['sh', SCRIPT, '--in-scope', 'out', *A_PASS], capture_output=True, text=True, timeout=60, env=kernel_says(d, high=high, max=maximum), cwd=d)
            self.assertIn('did not hold', done.stderr, (high, maximum))

    def test_a_scope_that_did_not_hold_the_run_back_ends_it_and_starts_no_other(self):
        with tempfile.TemporaryDirectory() as d:
            write_fake(d, 'systemd-run', 'echo asked again; exit 0')
            done = subprocess.run(['sh', SCRIPT, '--in-scope', 'out', *A_PASS], capture_output=True, text=True, timeout=60, env=kernel_says(d, high='max'), cwd=d)
        self.assertEqual((done.returncode, done.stdout), (1, ''))
        self.assertIn('did not hold', done.stderr)

    def test_inside_the_scope_there_is_no_session_bus_through_which_chromium_could_leave_it(self):
        with tempfile.TemporaryDirectory() as d:
            seen = os.path.join(d, 'seen')      # python3 is the first thing a run starts
            write_fake(d, 'python3', f'case "$1" in */loop_home.py) exit 0 ;; esac      # the check of the home, before the lines of the scope (A11-1032)\nprintf "%s" "$DBUS_SESSION_BUS_ADDRESS" > "{seen}"\nexit 1')
            subprocess.run(['sh', SCRIPT, '--in-scope', os.path.join(d, 'out'), *A_PASS], capture_output=True, text=True, timeout=60, env={**kernel_says(d), 'DBUS_SESSION_BUS_ADDRESS': 'unix:path=/run/a-bus'})
            with open(seen) as f: self.assertEqual(f.read(), 'disabled:')

    def whole_pass(self, d, npx=None, pages_to_a_batch=('a',), killed=0, batches=2, kernel=None, args=(), how=A_PASS, **asked):
        """A whole pass inside its scope, with stand-ins that read nothing and score nothing. `npx` is run for each batch; by default it leaves a report, a summary and a runtime's log."""
        env = {**kernel_says(d, killed=killed, **(kernel or {})), **asked}
        real_node = shutil.which('node')      # the budget's answer is read by node (budget.sh); every other use of node in a pass is a stand-in
        write_fake(d, 'node', f'case "$*" in *Number.isInteger*) exec "{real_node}" "$@" ;; esac; exit 0')
        write_fake(d, 'npx', npx or ('echo "$WORKERS" >> ' + d + '/workers; mkdir -p test-results/announcement-emulator; echo said > test-results/announcement-emulator/worker-0.log; '
                                     'echo {} > test-results/report.json; echo {} > test-results/announcement-emulator/run.json'))
        listed = lambda n: json.dumps([{'address': f'{a}{n or ""}'} for a in pages_to_a_batch])      # each file's pages are its own
        batches = '; '.join(f"printf '%s' '{listed(n)}' > \"$5/pages-{n:03}.json\"; echo \"$5/pages-{n:03}.json\"" for n in range(batches))
        # the choice of the pages, the naming of the last full pass and the writing of pass.json are the real ones; the scoring of the two sides is test_only_pages.py's, and here only what it is asked is kept
        real = f'*/pass_time.py\\ *|*/reading_turn.py\\ copies|*/reading_turn.py\\ mine|*/page_queue.py\\ *|*/page_times.py\\ *|*/pass_scope.py\\ promote|*/only_pages.py\\ select|*/only_pages.py\\ remember|*/replay_pass.py\\ note|*/miss_groups.py\\ previous|*/host_rounds.py\\ *|-c\\ *) exec "{sys.executable}" "$@" ;;'
        # the copy's limit is test_copy_limit.py's and test_a11_1057_two_copies.py's: here the command is run as it is, and the kills of the copies are what the test says
        stood_in = f'*/copy_limit.py\\ run) echo "$4" >> {d}/copies; WORKERS="$4"; export WORKERS; shift 7; exec "$@" ;; */copy_limit.py\\ kills) echo "${{COPY_KILLS:-0}}"; exit 0 ;; */only_pages.py\\ score) echo "$EMU_DOWNLOADS" >> {d}/scored-by; shift 2; printf "%s\\n" "$@" > {d}/scored-with; exit 0 ;; */replay_pass.py\\ commit) echo abc123; exit 0 ;; */emu/paths.py\\ ) echo "$DEFAULT_DOWNLOADS"; exit 0 ;;'
        figure = json.dumps({'readings': [{'reading': 'devtools-linux', 'build': build} for build in (A, B)]})
        # the grouping of the misses is test_miss_groups.py's: here only what it is asked is kept
        write_fake(d, 'python3', f'case "$1 $2" in {real} {stood_in} */miss_groups.py\\ build) shift 2; printf "%s\\n" "$@" > {d}/grouped-with; exit ${{GROUPING_EXIT:-0}} ;; esac\n'
                                 f'case "$2" in whole) [ -z "$KILLED" ] || exit 1 ;; pages) echo \'[{{"address": "a"}}]\' > "$3" ;; pages-file) echo /dev/null ;; only) echo "$4" > {d}/narrowed ;; batches) echo "$4${{6:+ $6}}" > {d}/batch-size; {batches} ;; meta) echo "{{}}" ;; '
                                 f"index) echo '{{}}' > \"$3/recordings.json\" ;; figure) echo \"$EMU_DOWNLOADS\" >> {d}/scored-by; echo '{figure}' > \"$3/dev-figure.json\" ;; "
                                 'merge) mkdir -p "$3/announcement-emulator"; echo {} > "$3/announcement-emulator/run.json"; echo {} > "$3/report.json" ;; esac\n'
                                 'while [ $# -gt 1 ]; do [ "$1" != --out ] || mkdir -p "$2"; shift; done')
        for build in (A, B): os.makedirs(os.path.join(d, 'home', 'projects', build))
        return subprocess.run(['sh', SCRIPT, '--in-scope', os.path.join(d, 'out'), *how, *args], capture_output=True, text=True, timeout=120, env=env)

    def a_before(self, d, figure=None):
        """A full pass on the host to be BEFORE: named as the last one, with a reading of each build."""
        out, readings = os.path.join(d, 'before'), os.path.join(d, 'before-readings')
        for build in (A, B):
            os.makedirs(os.path.join(readings, build))
            with open(os.path.join(readings, build, 'report.json'), 'w') as f: f.write('{}')
        os.makedirs(out); os.makedirs(os.path.join(d, '.local', 'share', 'a11ign'), exist_ok=True)
        with open(os.path.join(out, 'pass.json'), 'w') as f: json.dump({'pass': 'b', 'readings': readings}, f)
        if figure:
            with open(os.path.join(out, 'dev-figure.json'), 'w') as f: json.dump(figure, f)
        with open(os.path.join(d, '.local', 'share', 'a11ign', 'dev-loop-last-full.json'), 'w') as f: json.dump({'out': out}, f)
        return out

    def only_pass(self, d, *args, **asked):
        return self.whole_pass(d, how=HOW, batches=asked.pop('batches', 8), args=args, ATOMAUT_BUDGET_JOBS=asked.pop('ATOMAUT_BUDGET_JOBS', '10'), **asked)

    def said(self, d, *path):
        with open(os.path.join(d, *path)) as f: return f.read()

    def guard(self):
        return [line.split()[0] for line in self.said(os.path.dirname(SCRIPT), 'guard-pages.txt').splitlines() if line and not line.startswith('#')]

    def test_a_pass_says_as_it_starts_how_long_it_should_take_and_keeps_what_it_took(self):
        with tempfile.TemporaryDirectory() as d:
            times = os.path.join(d, '.local', 'share', 'a11ign', 'dev-loop-pass-times.json'); os.makedirs(os.path.dirname(times))
            with open(times, 'w') as f: json.dump({'reading-full': {'pages': 2, 'cores': 1, 'seconds': 600}}, f)
            npx = 'sleep 1; mkdir -p test-results/announcement-emulator; echo {} > test-results/report.json; echo {} > test-results/announcement-emulator/run.json'
            done = self.whole_pass(d, npx=npx, SHARDS='2', ATOMAUT_BUDGET_JOBS='10')
            self.assertEqual(done.returncode, 0, done.stderr)
            said = done.stdout.index('expected to take about 10 min and to end at about ')
            self.assertLess(said, done.stdout.index(' reading in '))
            self.assertIn('(2 pages on 1 copies, from the time a page of the last full reading)', done.stdout)      # one page in each of two builds: a build is read in no more copies than it has pages
            with open(times) as f: kept = json.load(f)['reading-full']
        self.assertEqual((kept['pages'], kept['cores']), (2, 2))
        self.assertTrue(2 <= kept['seconds'] < 60, kept)

    def test_a_reading_on_a_lease_it_asked_for_itself_is_not_told_to_start_outside_one(self):
        with tempfile.TemporaryDirectory() as d:
            done = self.whole_pass(d, batches=3, ATOMAUT_BUDGET_JOBS='4', DEV_LOOP_TURN='waits')
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn('with 3 shards', done.stdout)
        self.assertNotIn('outside a lease', done.stdout)

    def test_a_pass_says_and_keeps_how_many_processes_the_cap_killed(self):
        with tempfile.TemporaryDirectory() as d:
            done = self.whole_pass(d, killed=3)
            self.assertEqual(done.returncode, 0, done.stderr)
            with open(os.path.join(d, 'out', 'pass.json')) as f: saved = json.load(f)
            with open(os.path.join(d, 'batch-size')) as f: self.assertEqual(f.read().strip(), '25')      # five pages to a worker's browser, without being asked
        self.assertEqual(saved['memoryKills'], 3)
        self.assertIn('processes killed at a memory limit: 3', done.stdout)

    def test_dev_loop_copies_starts_that_many_shards_whatever_the_lease_and_memory_high_would_lower_them_to(self):
        with tempfile.TemporaryDirectory() as d:
            self.a_before(d)
            done = self.whole_pass(d, how=HOW, args=['--only', '18527'], batches=16, DEV_LOOP_COPIES='16', ATOMAUT_BUDGET_JOBS='5')
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual(self.said(d, 'batch-size').strip(), '1')      # a file for each page
            self.assertFalse(os.path.exists(os.path.join(d, '.local', 'share', 'a11ign', 'dev-loop-page-times.json')))      # nor what the pages are
            self.assertFalse(os.path.exists(os.path.join(d, '.local', 'share', 'a11ign', 'dev-loop-pass-times.json')))      # 16 cores are not what the next pass is timed by
        self.assertEqual(self.opening(done)[0], f'reading in {A} with 16 shards (DEV_LOOP_COPIES=16, on a lease of 5 cores)')

    def test_a_reading_inside_anothers_turn_takes_no_slot_and_without_one_is_refused_while_both_are_held(self):
        for told, status in ((True, 0), (False, 2)):
            with self.subTest(told=told), tempfile.TemporaryDirectory() as d:
                self.a_before(d)
                folder = os.path.join(d, '.local', 'share', 'a11ign')
                with open(os.path.join(folder, 'dev-loop-reading.lock'), 'a') as first, open(os.path.join(folder, 'dev-loop-reading-2.lock'), 'a') as second:
                    for f in (first, second): fcntl.flock(f, fcntl.LOCK_EX)
                    done = self.whole_pass(d, how=HOW, args=['--only', '18527'], batches=8, DEV_LOOP_COPIES='8', ATOMAUT_BUDGET_JOBS='8', **({'DEV_LOOP_TURN_HELD': str(os.getpid())} if told else {}))
                self.assertEqual(done.returncode, status, done.stderr)
                self.assertEqual(self.said(d, '.local', 'share', 'a11ign', 'dev-loop-reading.lock'), '')
                self.assertNotIn('the older passes', done.stdout)

    def test_dev_loop_copies_is_8_to_16_of_a_few_pages_and_the_only_count_given(self):
        for args, env, why in ((['--only', '18527'], {'DEV_LOOP_COPIES': '7'}, 'is 8 to 16'), (['--only', '18527'], {'DEV_LOOP_COPIES': '17'}, 'is 8 to 16'), (['--only', '18527'], {'DEV_LOOP_COPIES': 'x'}, 'is 8 to 16'),
                               (['--full', 'why'], {'DEV_LOOP_COPIES': '12'}, 'is for --only'), (['--only', '18527'], {'DEV_LOOP_COPIES': '12', 'SHARDS': '3'}, 'give no SHARDS or WORKERS'),
                               (['--only', '18527'], {'DEV_LOOP_COPIES': '12', 'WORKERS': '3'}, 'give no SHARDS or WORKERS')):
            with self.subTest(args=args, env=env), tempfile.TemporaryDirectory() as d:
                done = subprocess.run(['sh', SCRIPT, '--in-scope', os.path.join(d, 'out'), *HOW, *args], capture_output=True, text=True, timeout=60, env={**kernel_says(d), **env})
                self.assertEqual(done.returncode, 2, done.stderr)
                self.assertIn(why, done.stderr)
                self.assertFalse(os.path.exists(os.path.join(d, 'out')))

    def test_no_more_shards_are_started_than_copies_of_the_limit_fit_the_runs_memory_high(self):
        """A11-1057: each shard's scope is beside the pass's, so its MemoryHigh no longer covers them."""
        with tempfile.TemporaryDirectory() as d:
            done = self.whole_pass(d, batches=8, kernel={'high': str(7 * GIB)}, ATOMAUT_BUDGET_JOBS='10', SHARDS='8')
            self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.opening(done)[0], f'reading in {A} with 5 shards (SHARDS=8, lowered to the 5 copies the memory free beside what the host keeps holds)')

    def test_the_kills_in_the_copies_own_groups_are_counted_with_the_passs(self):
        with tempfile.TemporaryDirectory() as d:
            done = self.whole_pass(d, killed=1, COPY_KILLS='4')
            self.assertEqual(done.returncode, 0, done.stderr)
            with open(os.path.join(d, 'out', 'pass.json')) as f: self.assertEqual(json.load(f)['memoryKills'], 5)

    def test_a_batch_is_read_by_no_more_workers_than_it_has_pages_and_its_runtime_logs_are_kept_and_its_pages_files_are_not(self):
        with tempfile.TemporaryDirectory() as d:
            done = self.whole_pass(d, pages_to_a_batch=('a',))
            self.assertEqual(done.returncode, 0, done.stderr)
            with open(os.path.join(d, 'workers')) as f: self.assertEqual(set(f.read().split()), {'1'})
            logs = sorted(n for n in os.listdir(os.path.join(d, 'out')) if n.startswith('runtime-'))
            self.assertIn(f'runtime-{A}-pages-001-worker-0.log', logs)
            self.assertFalse(os.path.exists(os.path.join(d, 'home', 'batches')))

    def test_shards_are_copies_that_each_take_a_run_for_a_page_at_a_time_in_a_copy_of_the_project_each(self):
        """A11-738, A11-1150: a run writes test-results beside its config, so each copy has a copy of the project."""
        with tempfile.TemporaryDirectory() as d:
            npx = ('echo "$WORKERS $(pwd)" >> ' + d + '/ran; sleep 1; mkdir -p test-results/announcement-emulator; echo {} > test-results/report.json; echo {} > test-results/announcement-emulator/run.json')
            done = self.whole_pass(d, npx=npx, batches=3, SHARDS='2')
            self.assertEqual(done.returncode, 0, done.stderr)
            with open(os.path.join(d, 'ran')) as f: ran = [line.split() for line in f]
            with open(os.path.join(d, 'out', 'workers.txt')) as f: self.assertEqual(f.read().strip(), '2')
            with open(os.path.join(d, 'batch-size')) as f: self.assertEqual(f.read().strip(), '1')      # a file for each page
        self.assertEqual([w for w, _ in ran], ['1'] * 6)      # a run for each of the 3 pages in each of the two builds
        self.assertEqual(len({where for _, where in ran}), 4, 'each copy in a project of its own for each build it reads')
        self.assertTrue(all('/project-' in where for _, where in ran))

    # a stand-in run that says which page file it was given, and takes a second so that both copies are reading
    PAGE_RUN = ('echo "${{CORPUS_PAGES##*/}}" >> {d}/ran; {before} sleep 1; mkdir -p test-results/announcement-emulator; echo \'{{"workers": []}}\' > test-results/announcement-emulator/run.json; echo {{}} > test-results/report.json')

    def times(self, d):
        return os.path.join(d, '.local', 'share', 'a11ign', 'dev-loop-page-times.json')

    def test_the_slowest_pages_are_taken_first_and_the_reading_says_what_was_idle_and_keeps_each_page_s_time(self):
        with tempfile.TemporaryDirectory() as d:
            # the stand-in pages files all name `a`, so each build's order is what the two files of the times say of it
            os.makedirs(os.path.dirname(self.times(d)))
            with open(self.times(d), 'w') as f: json.dump({'builds': {A: {'a': 500}}, 'rest': {'full': 100}}, f)
            done = self.whole_pass(d, npx=self.PAGE_RUN.format(d=d, before=''), batches=1, SHARDS='2', ATOMAUT_BUDGET_JOBS='10')
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertIn('(2 page reads on 1 copies, from each page\'s last time; 2 min of it beside the reading)', done.stdout)
            self.assertIn(f'idle copy-minutes in {A}: 0.0', done.stdout)
            self.assertIn(f'slowest in {B}:', done.stdout)
            with open(self.times(d)) as f: kept = json.load(f)
            with open(os.path.join(d, 'out', 'pass.json')) as f: saved = json.load(f)
        self.assertTrue(1 <= kept['builds'][A]['a'] < 60, kept)
        self.assertTrue(1 <= kept['builds'][B]['a'] < 60, kept)
        self.assertLess(kept['rest']['full'], 60)
        self.assertEqual((saved['expectedSeconds'], saved['idleCopyMinutes']), (1100, {A: 0.0, B: 0.0}))

    def test_a_page_whose_run_left_nothing_is_read_again_by_another_copy_and_the_log_names_the_one_that_died(self):
        with tempfile.TemporaryDirectory() as d:
            once = f'[ -f {d}/died ] || {{ touch {d}/died; exit 1; }};'
            done = self.whole_pass(d, npx=self.PAGE_RUN.format(d=d, before=once), batches=1, SHARDS='2')
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertIn('copy 1 died on page a: read again by copy 2', done.stderr)
            with open(os.path.join(d, 'ran')) as f: self.assertEqual(f.read().split(), ['pages-000.json'] * 3)      # the dead run, the one that took its place, and the other build's

    def test_the_log_of_a_run_that_died_is_kept_beside_the_log_of_the_run_that_took_its_place(self):
        with tempfile.TemporaryDirectory() as d:
            log = 'mkdir -p test-results/announcement-emulator; if [ -f {d}/died ]; then echo second > test-results/announcement-emulator/worker-0.log; else touch {d}/died; echo first > test-results/announcement-emulator/worker-0.log; exit 1; fi;'.format(d=d)
            done = self.whole_pass(d, npx=self.PAGE_RUN.format(d=d, before=log), batches=1, SHARDS='2')
            self.assertEqual(done.returncode, 0, done.stderr)
            said = [self.said(d, 'out', n).strip() for n in sorted(os.listdir(os.path.join(d, 'out'))) if n.startswith(f'runtime-{A}-pages-000')]
        self.assertEqual(sorted(said), ['first', 'second'])

    def test_the_recordings_header_is_made_once_for_each_build_and_not_for_each_page(self):
        """Making it takes the build's lock, which another reading's build holds for minutes."""
        with tempfile.TemporaryDirectory() as d:
            run = self.PAGE_RUN.format(d=d, before='echo "$AE_RECORD_META" >> ' + d + '/metas; mkdir -p test-results/announcement-emulator; echo {{}} > test-results/announcement-emulator/records-0.json;')
            write_fake(d, 'flock', f'case "$*" in *replay_pass.py\\ meta*) echo made >> {d}/made ;; esac; exec /usr/bin/flock "$@"')
            done = self.whole_pass(d, npx=run, batches=3, args=['--record'], SHARDS='2')
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual(len(self.said(d, 'made').split()), 2)
            self.assertEqual(self.said(d, 'metas').split(), ['{}'] * 6)

    def test_a_page_that_dies_twice_leaves_its_build_with_no_reading(self):
        with tempfile.TemporaryDirectory() as d:
            never = 'case "$(pwd)" in */project-*) exit 1 ;; esac;'
            done = self.whole_pass(d, npx=self.PAGE_RUN.format(d=d, before=never), batches=1, SHARDS='2')
            self.assertEqual(done.returncode, 1, done.stdout)
            self.assertIn(f'not every page of {A} was read once', done.stderr)
            with open(os.path.join(d, 'ran')) as f: self.assertEqual(len(f.read().split()), 4)      # twice in each build
            self.assertFalse(os.path.exists(os.path.join(d, 'home', 'readings', 'pass-1', A)))

    def opening(self, done):
        """The opening line of each build's reading, without its time."""
        return [line.split(' ', 2)[2] for line in done.stdout.splitlines() if line.startswith('== ') and ' reading in ' in line]

    def test_the_copies_started_are_what_the_cores_of_the_lease_carry(self):
        """A11-1090: the round trip, for each number of copies a reading may take: a lease given in full carries what was asked."""
        for copies in range(1, 17):
            with self.subTest(copies=copies), tempfile.TemporaryDirectory() as d:
                done = self.whole_pass(d, batches=copies, kernel={'high': str(40 * GIB), 'total': 64}, SHARDS=str(copies), ATOMAUT_BUDGET_JOBS=str(reading_turn.cores_for(copies, 120)))
                self.assertEqual(done.returncode, 0, done.stderr)
                said = 'with 1 workers, in batches' if copies == 1 else f'with {copies} shards'
                self.assertEqual(self.opening(done)[0], f'reading in {A} {said} (SHARDS={copies})')

    def test_a_lease_of_15_cores_gives_12_copies_only_where_shards_asks_for_them(self):
        for asked, opening in (({'SHARDS': '12'}, '12 shards (SHARDS=12)'), ({}, '8 shards (default: min of 8 and the 12 copies a lease of 15 cores carries)'),
                               ({'SHARDS': '40'}, '12 shards (SHARDS=40, lowered to the 16 copies a reading may take, lowered to the 12 copies a lease of 15 cores carries)')):
            with self.subTest(asked), tempfile.TemporaryDirectory() as d:
                done = self.whole_pass(d, batches=12, kernel={'high': str(40 * GIB), 'total': 64}, ATOMAUT_BUDGET_JOBS='15', **asked)
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertEqual(self.opening(done)[0], f'reading in {A} with {opening}')

    def test_shards_above_16_are_lowered_to_16_and_the_opening_line_says_so(self):
        with tempfile.TemporaryDirectory() as d:
            done = self.whole_pass(d, batches=16, kernel={'high': str(40 * GIB), 'total': 64}, SHARDS='40', ATOMAUT_BUDGET_JOBS='20')
            self.assertEqual(done.returncode, 0, done.stderr)
        self.assertEqual(self.opening(done)[0], f'reading in {A} with 16 shards (SHARDS=40, lowered to the 16 copies a reading may take)')

    def test_in_containers_a_reading_takes_the_copies_the_server_was_measured_to_carry(self):
        for asked, opening in (({}, '24 shards (default: the 24 containers the server was measured to carry)'), ({'SHARDS': '40'}, '24 shards (SHARDS=40, lowered to the 24 copies a reading may take)'),
                               ({'SHARDS': '3'}, '3 shards (SHARDS=3)')):
            with self.subTest(asked), tempfile.TemporaryDirectory() as d:
                done = self.whole_pass(d, batches=24, kernel={'high': str(110 * GIB), 'total': 128}, FORESAY_COPY_IN='pod', **asked)
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertEqual(self.opening(done)[0], f'reading in {A} with {opening}')

    def test_more_than_8_shards_are_counted_by_the_same_rule_and_are_not_the_next_passs_time(self):
        """At COPY_MIB each, 12 copies would need 27 GiB; they use 1037 MiB each, with room for one to grow."""
        with tempfile.TemporaryDirectory() as d:
            done = self.whole_pass(d, batches=12, kernel={'high': str(14 * GIB)}, SHARDS='12', ATOMAUT_BUDGET_JOBS='15', ATOMAUT_BUDGET_MEMORY=str(13711 * 1024 ** 2))
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertFalse(os.path.exists(os.path.join(d, '.local', 'share', 'a11ign', 'dev-loop-pass-times.json')))
        self.assertEqual(self.opening(done)[0], f'reading in {A} with 12 shards (SHARDS=12)')

    def test_a_short_lease_gives_the_copies_its_cores_and_memory_carry_and_says_why(self):
        for cores, mib, opening in (('10', 13312, '8 shards (SHARDS=12, lowered to the 8 copies a lease of 10 cores carries)'),      # the memory 12 asked for does not cut the 8 again
                                    ('15', 10000, "8 shards (SHARDS=12, lowered to the 8 copies the lease's 9.8 GB hold)"),
                                    ('15', 9500, "7 shards (SHARDS=12, lowered to the 7 copies the lease's 9.3 GB hold)")):      # no step at 8
            with self.subTest(cores=cores, mib=mib), tempfile.TemporaryDirectory() as d:
                done = self.whole_pass(d, batches=12, kernel={'high': str(40 * GIB), 'total': 64}, SHARDS='12', ATOMAUT_BUDGET_JOBS=cores,
                                       ATOMAUT_BUDGET_MEMORY=str(mib * 1024 ** 2))
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertEqual(self.opening(done)[0], f'reading in {A} with {opening}')

    def test_owner_15s_lease_of_9_cores_and_8_gb_gives_7_shards(self):
        """A11-1109: it gave 3, as 8 copies or fewer were each counted at COPY_MIB."""
        free = 'lowered to the 11 copies the memory free beside what the host keeps holds'
        for asked, opening in (({'SHARDS': '12', 'DEV_LOOP_LOWERED': f'11 {free}'}, f'SHARDS=12, {free}, lowered to the 7 copies a lease of 9 cores carries'),
                               ({}, 'default: min of 8 and the 7 copies a lease of 9 cores carries')):
            with self.subTest(asked), tempfile.TemporaryDirectory() as d:
                done = self.whole_pass(d, batches=7, kernel={'high': str(40 * GIB), 'total': 64}, ATOMAUT_BUDGET_JOBS='9', ATOMAUT_BUDGET_MEMORY=str(8602 * 1024 ** 2), **asked)
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertEqual(self.opening(done)[0], f'reading in {A} with 7 shards ({opening})')

    def test_the_opening_line_names_what_lowered_the_copies_and_the_cores_only_where_the_lease_came_back_short(self):
        """A11-1109: what lowered them before the lease was asked for is told in DEV_LOOP_LOWERED (reading_turn.py)."""
        free = 'lowered to the 6 copies the memory free beside what the host keeps holds'
        few = 'lowered to the 3 copies the memory free beside what the host keeps holds'
        other = 'lowered to the 4 shards the other reading leaves'
        pages = 'lowered to the 3 pages to read'
        for cores, asked, shards, opening in (('8', {'DEV_LOOP_LOWERED': f'6 {free}'}, 6, f'default: {free}'),
                                              ('5', {'DEV_LOOP_LOWERED': f'4 {other}', 'SHARDS': '12'}, 4, f'SHARDS=12, {other}'),
                                              ('4', {'DEV_LOOP_LOWERED': f'3 {pages}'}, 3, f'default: {pages}'),
                                              ('5', {'DEV_LOOP_LOWERED': f'6 {free}'}, 4, f'default: {free}, lowered to the 4 copies a lease of 5 cores carries'),
                                              ('4', {'DEV_LOOP_LOWERED': f'3 {few}', 'WORKERS': '5'}, 3, f'default: lowered to WORKERS=5, {few}'),
                                              ('4', {'WORKERS': '3'}, 3, 'default: lowered to WORKERS=3'),
                                              ('5', {'SHARDS': '6'}, 4, 'SHARDS=6, lowered to the 4 copies a lease of 5 cores carries'),
                                              ('4', {'WORKERS': '5'}, 3, 'default: min of 8 and the 3 copies a lease of 4 cores carries')):
            with self.subTest(cores=cores, asked=asked), tempfile.TemporaryDirectory() as d:
                done = self.whole_pass(d, batches=shards, ATOMAUT_BUDGET_JOBS=cores, **asked)
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertEqual(self.opening(done)[0], f'reading in {A} with {shards} shards ({opening})')
                self.assertEqual('outside a lease' in done.stdout, opening.startswith('default') and ' cores carries' in opening)      # said of the default whose cores are short

    def test_workers_that_lower_the_default_are_not_blamed_on_the_lease(self):
        with tempfile.TemporaryDirectory() as d:
            done = self.whole_pass(d, batches=3, ATOMAUT_BUDGET_JOBS='8', WORKERS='3')
        self.assertEqual(self.opening(done)[0], f'reading in {A} with 3 shards (default: lowered to WORKERS=3)', done.stderr)
        self.assertNotIn('outside a lease', done.stdout)

    def test_workers_that_is_not_a_number_of_at_least_1_is_refused(self):
        """WORKERS=0 gave the batch path no worker."""
        for workers in ('0', '00', 'abc', '-1'):
            with self.subTest(workers), tempfile.TemporaryDirectory() as d:
                done = self.whole_pass(d, WORKERS=workers, ATOMAUT_BUDGET_JOBS='8')
                self.assertEqual(done.returncode, 2, done.stderr)
                self.assertIn('WORKERS is a number of workers, at least 1', done.stderr)

    def test_shards_that_is_not_a_number_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            done = self.whole_pass(d, SHARDS='abc', ATOMAUT_BUDGET_JOBS='8')
        self.assertEqual(done.returncode, 2, done.stderr)
        self.assertIn('SHARDS is a number of copies', done.stderr)

    def test_a_lease_whose_memory_carries_fewer_than_its_cores_gives_that_many_shards_and_that_many_workers(self):
        for asked, opening in (({}, "5 shards (default: min of 8 and the 8 copies a lease of 10 cores carries, lowered to the 5 copies the lease's 7.0 GB hold)"), ({'SHARDS': '1'}, '3 workers, in batches (SHARDS=1)')):
            with self.subTest(asked), tempfile.TemporaryDirectory() as d:
                done = self.whole_pass(d, batches=5, kernel={'high': str(40 * GIB), 'total': 64}, ATOMAUT_BUDGET_JOBS='10', ATOMAUT_BUDGET_MEMORY=str(7 * GIB), **asked)
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertEqual(self.opening(done)[0], f'reading in {A} with {opening}')

    def test_with_no_budget_shards_above_8_are_lowered_by_the_memory_alone(self):
        for high, shards in ((40, 12), (10, 8), (8, 6)):
            with self.subTest(high=high), tempfile.TemporaryDirectory() as d:
                done = self.whole_pass(d, batches=12, kernel={'high': str(high * GIB), 'total': 64}, SHARDS='12')
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertTrue(self.opening(done)[0].startswith(f'reading in {A} with {shards} shards (SHARDS=12'), self.opening(done))

    def test_with_shards_unset_a_build_is_read_in_8_shards_though_the_board_says_one_job_is_free_beside_the_lease(self):
        """A11-786: a lease of 11 on a calm host, the board answers 1 (what is free beside it): the reader was cut to 1 and read a build in 45 min."""
        with tempfile.TemporaryDirectory() as d:
            write_fake(d, 'atomaut', 'echo \'{"jobs":1}\'')
            ran = os.path.join(d, 'ran')
            npx = ('echo "$WORKERS" >> ' + ran + '; mkdir -p test-results/announcement-emulator; echo {} > test-results/report.json; echo {} > test-results/announcement-emulator/run.json')
            done = self.whole_pass(d, npx=npx, batches=8, kernel={'high': str(20 * GIB)}, ATOMAUT_BUDGET_JOBS='11')
            self.assertEqual(done.returncode, 0, done.stderr)
            with open(ran) as f: self.assertEqual(len(f.read().split()), 16)      # 8 shards, in each of the two builds
            with open(os.path.join(d, 'out', 'workers.txt')) as f: self.assertEqual(f.read().strip(), '8')
        self.assertEqual(self.opening(done), [f'reading in {b} with 8 shards (default: min of 8 and the 9 copies a lease of 11 cores carries)' for b in (A, B)])

    def test_with_shards_unset_a_small_lease_gives_that_many_shards_and_a_lease_of_one_the_batch_path_that_says_how_to_ask_for_more(self):
        with tempfile.TemporaryDirectory() as d:
            done = self.whole_pass(d, batches=5, ATOMAUT_BUDGET_JOBS='7')
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual(self.opening(done)[0], f'reading in {A} with 5 shards (default: min of 8 and the 5 copies a lease of 7 cores carries)')
            self.assertIn('only 7 cores are leased, which carry 5 of 8 copies: started outside a lease, this script asks for its own', done.stdout)
        with tempfile.TemporaryDirectory() as d:
            done = self.whole_pass(d, ATOMAUT_BUDGET_JOBS='1')
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual(self.opening(done)[0], f'reading in {A} with 1 workers, in batches (default: min of 8 and the 1 copies a lease of 1 cores carries)')
            self.assertIn('only 1 cores are leased, which carry 1 of 8 copies: ', done.stdout)
            with open(os.path.join(d, 'batch-size')) as f: self.assertEqual(f.read().strip(), '5')

    def test_a_full_lease_says_nothing_of_asking_for_more(self):
        with tempfile.TemporaryDirectory() as d:
            done = self.whole_pass(d, batches=8, kernel={'high': str(20 * GIB)}, ATOMAUT_BUDGET_JOBS='10')
            self.assertNotIn('outside a lease', done.stdout)

    def test_shards_asked_for_override_the_default_and_workers_takes_fewer(self):
        with tempfile.TemporaryDirectory() as d:
            done = self.whole_pass(d, batches=2, SHARDS='2', ATOMAUT_BUDGET_JOBS='11')
            self.assertEqual(self.opening(done)[0], f'reading in {A} with 2 shards (SHARDS=2)')
        with tempfile.TemporaryDirectory() as d:
            done = self.whole_pass(d, batches=2, WORKERS='2', ATOMAUT_BUDGET_JOBS='11')
            self.assertEqual(self.opening(done)[0], f'reading in {A} with 2 shards (default: lowered to WORKERS=2)')
        with tempfile.TemporaryDirectory() as d:
            done = self.whole_pass(d, SHARDS='1', ATOMAUT_BUDGET_JOBS='11')
            self.assertEqual(self.opening(done)[0], f'reading in {A} with 5 workers, in batches (SHARDS=1)')
            with open(os.path.join(d, 'batch-size')) as f: self.assertEqual(f.read().strip(), '25')

    def test_with_no_budget_and_shards_unset_the_batch_path_is_kept(self):
        with tempfile.TemporaryDirectory() as d:
            done = self.whole_pass(d)
            self.assertEqual(self.opening(done)[0], f'reading in {A} with 5 workers, in batches (default: no budget)')
            self.assertNotIn('--jobs=8', done.stdout)

    def pressed(self, d, *jobs):
        """An `atomaut` whose n-th ask answers the n-th of `jobs`, and every later one the last; and a `sleep` that returns at once."""
        counter = os.path.join(d, 'asks')
        cases = ''.join(f'{n}) j={j} ;; ' for n, j in enumerate(jobs[:-1], 1))
        write_fake(d, 'atomaut', f'echo x >> "{counter}"; case "$(($(wc -l < "{counter}")))" in {cases}*) j={jobs[-1]} ;; esac; echo "{{\\"jobs\\":$j,\\"reason\\":\\"under pressure\\"}}"')
        write_fake(d, 'sleep', 'exit 0')

    def test_a_build_that_starts_under_pressure_waits_and_is_read_in_8_shards(self):
        """A11-868: it was read with 1 worker in batches, while the pass kept its 8 jobs."""
        with tempfile.TemporaryDirectory() as d:
            self.pressed(d, 0, 0, 3)
            done = self.whole_pass(d, batches=8, kernel={'high': str(20 * GIB)}, ATOMAUT_BUDGET_JOBS='10')      # 8 copies of 2304 MiB need 18 GiB (A11-1057)
            self.assertEqual(done.returncode, 0, done.stderr)
            with open(os.path.join(d, 'out', 'workers.txt')) as f: self.assertEqual(f.read().strip(), '8')
            self.assertIn('waiting for the board', done.stderr)
        self.assertEqual(self.opening(done), [f'reading in {b} with 8 shards (default: min of 8 and the 8 copies a lease of 10 cores carries)' for b in (A, B)])

    def test_a_host_that_never_calms_ends_the_pass_with_75_and_starts_no_browser(self):
        for asked in ({}, {'SHARDS': '1'}):
            with tempfile.TemporaryDirectory() as d:
                self.pressed(d, 0)
                done = self.whole_pass(d, ATOMAUT_BUDGET_JOBS='8', **asked)
                self.assertEqual(done.returncode, 75, (asked, done.stdout, done.stderr))
                self.assertFalse(os.path.exists(os.path.join(d, 'workers')))
                self.assertIn(f'not read: {A} {B}', done.stderr)

    def test_a_pass_that_gives_up_at_its_second_build_keeps_the_first_and_names_the_other(self):
        with tempfile.TemporaryDirectory() as d:
            self.pressed(d, *[10] * 8, 0)      # an ask for each of the first build's batches, then none
            done = self.whole_pass(d, batches=8, ATOMAUT_BUDGET_JOBS='10', SHARDS='1')      # the batch path: a queue's reading asks the board once for both builds (A11-1194)
            self.assertEqual(done.returncode, 75, done.stderr)
            kept, = os.listdir(os.path.join(d, 'home', 'readings', 'unfinished'))
            self.assertTrue(os.path.exists(os.path.join(d, 'home', 'readings', 'unfinished', kept, A, 'report.json')))
            self.assertFalse(os.path.exists(os.path.join(d, 'home', 'readings', 'pass-1')))
            self.assertIn(f'not read: {B}\n', done.stderr)

    def test_the_board_is_asked_again_before_each_batch_and_one_that_gives_no_job_stops_the_next_batch(self):
        with tempfile.TemporaryDirectory() as d:
            self.pressed(d, 5, 0)
            done = self.whole_pass(d, pages_to_a_batch=('a', 'b', 'c', 'd'), batches=3, kernel={'high': str(40 * GIB), 'total': 64}, ATOMAUT_BUDGET_JOBS='5', SHARDS='1')
            self.assertEqual(done.returncode, 75, done.stderr)
            with open(os.path.join(d, 'workers')) as f: self.assertEqual(f.read().split(), ['4'])

    def test_only_reads_the_pages_and_the_guard_and_scores_them_before_and_after_with_no_figure(self):
        with tempfile.TemporaryDirectory() as d:
            before = self.a_before(d)
            done = self.only_pass(d, '--only', '18527,18521')
            self.assertEqual(done.returncode, 0, done.stderr)
            readings = os.path.join(d, 'home', 'readings', 'pass-1')
            self.assertEqual(self.said(d, 'narrowed').strip(), ','.join(['18527', '18521', *self.guard()]))
            self.assertEqual(self.said(d, 'scored-with').split('\n')[:-1], [os.path.join(d, 'out.unfinished'), '--readings', readings, '--only', '18527,18521', '--before', before])
            saved = json.loads(self.said(d, 'out', 'pass.json'))
            self.assertEqual((saved['only'], saved['workers'], saved['readings'], saved['commit']), ('18527,18521', 8, readings, 'abc123'))
            self.assertIsInstance(saved['wallSeconds'], int)
            self.assertFalse(os.path.exists(os.path.join(d, 'out', 'dev-figure.json')))
            self.assertFalse(os.path.exists(os.path.join(d, 'out', 'scored')))
            self.assertEqual(json.loads(self.said(d, '.local', 'share', 'a11ign', 'dev-loop-last-full.json')), {'out': before})      # an --only run is never the last full pass
            again = subprocess.run(['sh', SCRIPT, '--in-scope', os.path.join(d, 'again'), '--primary-only', '--score-only', readings, 'devtools-linux'],
                                   capture_output=True, text=True, timeout=60, env=kernel_says(d))
        self.assertEqual(again.returncode, 2, again.stderr)
        self.assertIn('it is not scored', again.stderr)

    def test_a_computer_with_no_nvda_source_of_its_own_scores_by_the_one_in_the_bundle(self):
        for run in (self.whole_pass, lambda d, **asked: self.only_pass(d, '--only', '18527', **asked)):
            with self.subTest(run=run), tempfile.TemporaryDirectory() as d:
                self.a_before(d)
                bundled = os.path.join(d, 'home', 'cache', A, '0.0.0-linux-x64'); os.makedirs(os.path.join(bundled, 'nvda-src', 'source'))
                done = run(d, EMU_DOWNLOADS='')
                self.assertEqual(done.returncode, 0, done.stderr)
                self.assertEqual(self.said(d, 'scored-by').strip(), bundled)

    def test_a_computer_with_nvda_source_scores_by_its_own(self):
        with tempfile.TemporaryDirectory() as d:
            own = os.path.join(d, 'own'); os.makedirs(os.path.join(own, 'nvda-src', 'source'))
            os.makedirs(os.path.join(d, 'home', 'cache', A, '0.0.0-linux-x64', 'nvda-src', 'source'))
            self.assertEqual(self.whole_pass(d, EMU_DOWNLOADS=own).returncode, 0)
            self.assertEqual(self.said(d, 'scored-by').strip(), own)

    def test_a_computer_whose_default_folder_holds_nvda_source_scores_by_that(self):
        with tempfile.TemporaryDirectory() as d:
            default = os.path.join(d, 'default'); os.makedirs(os.path.join(default, 'nvda-src', 'source'))
            os.makedirs(os.path.join(d, 'home', 'cache', A, '0.0.0-linux-x64', 'nvda-src', 'source'))
            self.assertEqual(self.whole_pass(d, EMU_DOWNLOADS='', DEFAULT_DOWNLOADS=default).returncode, 0)
            self.assertEqual(self.said(d, 'scored-by').strip(), '')      # none is said: the scorer finds the default folder itself

    def test_only_takes_the_worst_pages_of_the_last_full_pass(self):
        figure = {'readings': [{'reading': 'devtools-linux', 'classes': [{'group': 'unexplained, stops', 'pages': {'http://capture-host:18527/': 9, 'http://capture-host:18521/': 5, 'http://capture-host:18112/': 1}}]}]}
        with tempfile.TemporaryDirectory() as d:
            self.a_before(d, figure)
            done = self.only_pass(d, '--only', 'worst:2')
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual(self.said(d, 'home', 'readings', 'pass-1', 'only.txt').strip(), '18527,18521')
        self.assertIn('2 pages asked for', done.stderr)

    def test_only_with_no_pass_to_be_before_ends_before_the_build(self):
        with tempfile.TemporaryDirectory() as d:
            done = self.whole_pass(d, how=['--primary-only'], args=['--only', '18527'])
            self.assertEqual(done.returncode, 2, done.stderr)
            self.assertIn('give --before <out dir>', done.stderr)
            self.assertNotIn('bundle', done.stdout)
            self.assertFalse(os.path.exists(os.path.join(d, 'home', 'readings')))

    def test_only_into_the_out_dir_of_a_pass_with_a_figure_ends_before_the_build(self):
        with tempfile.TemporaryDirectory() as d:
            self.a_before(d)
            os.makedirs(os.path.join(d, 'out', 'scored'))
            done = self.whole_pass(d, how=['--primary-only'], args=['--only', '18527'])
            self.assertEqual(done.returncode, 2, done.stderr)
            self.assertIn('holds a pass with a figure', done.stderr)
            self.assertNotIn('bundle', done.stdout)

    def test_only_scores_the_build_that_was_kept_and_still_fails(self):
        with tempfile.TemporaryDirectory() as d:
            self.a_before(d)
            one_build = 'mkdir -p test-results/announcement-emulator; echo {} > test-results/announcement-emulator/run.json; case "$PWD" in */' + B + '*) ;; *) echo {} > test-results/report.json ;; esac'
            done = self.only_pass(d, '--only', '18527', npx=one_build, SHARDS='1')
            self.assertEqual(done.returncode, 1, done.stdout)
            self.assertTrue(os.path.exists(os.path.join(d, 'scored-with')))

    def test_only_that_gives_up_before_a_build_is_read_leaves_its_pass_number_free(self):
        with tempfile.TemporaryDirectory() as d:
            self.a_before(d)
            self.pressed(d, 0)
            done = self.only_pass(d, '--only', '18527')
            self.assertEqual(done.returncode, 75, done.stderr)
            self.assertFalse(os.path.exists(os.path.join(d, 'home', 'readings', 'pass-1')))

    def test_a_run_that_is_refused_leaves_the_out_dir_as_it_was(self):
        with tempfile.TemporaryDirectory() as d:
            self.a_before(d)
            os.makedirs(os.path.join(d, 'home', 'readings', 'pass-1')); os.makedirs(os.path.join(d, 'out'))
            for name in ('pass.json', 'only-pages.txt'):
                with open(os.path.join(d, 'out', name), 'w') as f: f.write('earlier')
            done = self.only_pass(d, '--only', '18527')      # HOW names pass 1, which was read
            self.assertEqual(done.returncode, 2, done.stderr)
            self.assertEqual([self.said(d, 'out', name) for name in ('pass.json', 'only-pages.txt')], ['earlier', 'earlier'])

    def test_readings_made_elsewhere_leave_the_linux_passs_pass_json_as_it_is(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(self.whole_pass(d).returncode, 0)
            linux = self.said(d, 'out', 'pass.json')
            open(os.path.join(d, 'out', 'miss-groups.md'), 'w').close()      # the Linux pass's, which stays as its pass.json does
            elsewhere = os.path.join(d, 'mac')
            for build in (A, B):
                os.makedirs(os.path.join(elsewhere, build))
                with open(os.path.join(elsewhere, build, 'report.json'), 'w') as f: f.write('{}')
            done = subprocess.run(['sh', SCRIPT, '--in-scope', os.path.join(d, 'out'), '--score-only', elsewhere, 'devtools-macos'], capture_output=True, text=True, timeout=120, env=kernel_says(d))
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual(self.said(d, 'out', 'pass.json'), linux)
            self.assertTrue(os.path.exists(os.path.join(d, 'out', 'miss-groups.md')))

    RECORDING = ('mkdir -p test-results/announcement-emulator; echo {} > test-results/report.json; echo {} > test-results/announcement-emulator/run.json; echo "[]" > test-results/announcement-emulator/records-0.json; '
                 'echo "{}" > "$(echo "$AE_RECORD" | sed s/%p/42/)"')

    def test_only_with_record_keeps_the_recordings_of_the_pages_and_never_moves_the_current_ones(self):
        with tempfile.TemporaryDirectory() as d:
            self.a_before(d)
            os.makedirs(os.path.join(d, 'home', 'recordings')); os.symlink('/the/full/one', os.path.join(d, 'home', 'recordings', 'current'))
            done = self.only_pass(d, '--only', '18527', '--record', npx=self.RECORDING, batches=1, SHARDS='1')
            self.assertEqual(done.returncode, 0, done.stderr)
            readings = os.path.join(d, 'home', 'readings', 'pass-1')
            self.assertEqual(self.said(readings, 'only.txt').strip(), '18527')
            self.assertEqual(sorted(os.listdir(os.path.join(readings, A, 'batches', 'pages-000'))), ['recording-42.jsonl.gz', 'records-0.json', 'report.json', 'run.json'])
            self.assertTrue(os.path.exists(os.path.join(readings, 'recordings.json')))
            self.assertEqual(os.readlink(os.path.join(d, 'home', 'recordings', 'current')), '/the/full/one')
            self.assertIn(f'replay_pass.sh <new out dir> --pass 1', done.stdout)

    def test_the_recordings_of_a_reading_with_a_killed_runtime_are_kept_apart_and_it_is_no_pass(self):
        with tempfile.TemporaryDirectory() as d:
            self.a_before(d)
            done = self.only_pass(d, '--only', '18527', '--record', npx=self.RECORDING, batches=1, SHARDS='1', KILLED='1')
            self.assertNotEqual(done.returncode, 0)
            readings = os.path.join(d, 'home', 'readings')
            (spoiled,) = [name for name in os.listdir(readings) if name.startswith('spoiled-pass-1-')]
            kept = os.path.join(readings, spoiled)
            for build in (A, B):
                self.assertEqual(sorted(os.listdir(os.path.join(kept, build, 'batches', 'pages-000'))), ['recording-42.jsonl.gz', 'records-0.json', 'report.json', 'run.json'])
                self.assertEqual(sorted(os.listdir(os.path.join(kept, build))), ['batches', 'report.json', 'run.json', 'times.json'])
            self.assertEqual(sorted(os.listdir(kept)), sorted([A, B, 'only.txt', 'recordings.json']))
            self.assertFalse(os.path.exists(os.path.join(readings, 'pass-1')))
            self.assertIn(f'--recordings {kept}', done.stderr)

    def last_full(self, d): return os.path.join(d, '.local', 'share', 'a11ign', 'dev-loop-last-full.json')

    def test_a_full_pass_keeps_its_reason_and_is_named_as_the_last_one_on_the_host(self):
        reason = 'the batch of "links" and \\ fields'
        with tempfile.TemporaryDirectory() as d:
            done = self.whole_pass(d, how=HOW, args=['--full', reason])
            self.assertEqual(done.returncode, 0, done.stderr)
            saved = json.loads(self.said(d, 'out', 'pass.json'))
            self.assertEqual((saved['full'], saved['commit']), (reason, 'abc123'))
            named = json.loads(self.said(self.last_full(d)))
            self.assertEqual((named['out'], named['reason'], named['commit']), (os.path.join(d, 'out'), reason, 'abc123'))

    def test_since_reads_only_while_the_last_full_pass_is_the_one_at_that_commit(self):
        """A11-1015: next_batch.py counts its batch from that pass, and another may have ended while this one waited for its turn."""
        for named, asked, status in (('abc123+2', 'abc123', 0), ('def456', 'abc123', 2), (None, 'abc123', 2)):
            with tempfile.TemporaryDirectory() as d:
                if named:
                    os.makedirs(os.path.dirname(self.last_full(d)))
                    with open(self.last_full(d), 'w') as f: json.dump({'out': '/elsewhere', 'commit': named}, f)
                done = self.whole_pass(d, how=HOW if status == 0 else ['--pass', '1', '--primary-only'], args=['--full', 'why', '--since', asked])
                self.assertEqual(done.returncode, status, (named, done.stderr))
                if status:
                    self.assertIn('the batch was read by another pass', done.stderr)
                    for made in ('out.unfinished', os.path.join('out', 'pass.json'), os.path.join('home', 'bundle'), os.path.join('home', 'readings')): self.assertFalse(os.path.exists(os.path.join(d, made)), made)

    def test_since_is_refused_without_full(self):
        with tempfile.TemporaryDirectory() as d:
            done = subprocess.run(['sh', SCRIPT, '--in-scope', os.path.join(d, 'out'), *HOW, '--only', '18527', '--since', 'abc123'], capture_output=True, text=True, timeout=60, env=kernel_says(d))
            self.assertEqual(done.returncode, 2, done.stderr)
            self.assertIn('--since is for --full', done.stderr)

    def test_a_pass_of_a_chosen_build_is_not_the_last_full_one(self):
        with tempfile.TemporaryDirectory() as d:
            done = self.whole_pass(d, DEV_LOOP_BUILDS=f'{A}=1.66.0')
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertFalse(os.path.exists(self.last_full(d)))

    def test_a_pass_with_a_build_that_was_not_kept_is_not_the_last_full_one(self):
        with tempfile.TemporaryDirectory() as d:
            one_build = 'mkdir -p test-results/announcement-emulator; echo {} > test-results/announcement-emulator/run.json; case "$PWD" in */' + B + '*) ;; *) echo {} > test-results/report.json ;; esac'
            done = self.whole_pass(d, npx=one_build)
            self.assertNotEqual(done.returncode, 0)
            self.assertFalse(os.path.exists(self.last_full(d)))

    def grouped_with(self, d): return self.said(d, 'grouped-with').splitlines()

    def test_a_full_pass_groups_its_misses_beside_the_pass_that_was_last_before_it(self):
        with tempfile.TemporaryDirectory() as d:
            before = self.a_before(d)
            tickets = os.path.join(d, 'tickets.json')
            with open(tickets, 'w') as f: f.write('[]')
            os.makedirs(os.path.join(d, 'out'))
            for name in ('miss-groups.md', 'miss-groups.json'): open(os.path.join(d, 'out', name), 'w').close()      # an earlier run's
            done = self.whole_pass(d, how=HOW, args=['--full', 'why', '--tickets', tickets])
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual(self.grouped_with(d), [os.path.join(d, 'out'), '--before', before, '--tickets', tickets])
            self.assertEqual(json.loads(self.said(self.last_full(d)))['out'], os.path.join(d, 'out'))
            self.assertEqual([n for n in os.listdir(os.path.join(d, 'out')) if n.startswith('miss-groups')], [])

    def test_a_grouping_that_fails_is_told_and_ends_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            done = self.whole_pass(d, GROUPING_EXIT='1')
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertIn('the misses were not grouped', done.stderr)
            self.assertEqual(self.grouped_with(d), [os.path.join(d, 'out')])      # no pass before and no list: neither is passed

    def test_a_pass_before_that_cannot_be_told_ends_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.dirname(self.last_full(d)))
            with open(self.last_full(d), 'w') as f: f.write('not json')
            done = self.whole_pass(d)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual(self.grouped_with(d), [os.path.join(d, 'out')])

    def test_a_pass_of_a_few_pages_or_that_only_scores_groups_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            self.a_before(d)
            done = self.only_pass(d, '--only', '18527')
            self.assertEqual(done.returncode, 0, done.stderr)
            readings = os.path.join(d, 'home', 'readings', 'pass-1')
            os.makedirs(os.path.join(d, 'again'))
            open(os.path.join(d, 'again', 'miss-groups.md'), 'w').close()
            os.remove(os.path.join(readings, 'only.txt'))
            again = self.whole_pass_scored(d, readings)
            self.assertEqual(again.returncode, 0, again.stderr)
            self.assertFalse(os.path.exists(os.path.join(d, 'grouped-with')))
            self.assertFalse(os.path.exists(os.path.join(d, 'again', 'miss-groups.md')))      # a table made again leaves no groups of the old one

    def whole_pass_scored(self, d, readings):
        return subprocess.run(['sh', SCRIPT, '--in-scope', os.path.join(d, 'again'), '--primary-only', '--score-only', readings, 'devtools-linux'],
                              capture_output=True, text=True, timeout=60, env=kernel_says(d))

    def test_no_table_of_units_means_no_grouping(self):
        with tempfile.TemporaryDirectory() as d:
            write_fake(d, 'sh', 'case "$1" in */units.sh) exit 1 ;; esac; exec /bin/sh "$@"')
            done = self.whole_pass(d)
            self.assertIn('the table of units was not built', done.stderr)
            self.assertFalse(os.path.exists(os.path.join(d, 'grouped-with')))

    def test_tickets_is_for_a_full_pass_and_a_file_that_is_there(self):
        with tempfile.TemporaryDirectory() as d:
            there = os.path.join(d, 'tickets.json'); open(there, 'w').close()
            for args, why in ((['--only', '18527', '--tickets', there], '--tickets is for --full'), (['--full', 'why', '--tickets', os.path.join(d, 'none')], 'there is no file')):
                done = subprocess.run(['sh', SCRIPT, '--in-scope', os.path.join(d, 'out'), *HOW, *args], capture_output=True, text=True, timeout=60, env=kernel_says(d))
                self.assertEqual(done.returncode, 2, (args, done.stderr))
                self.assertIn(why, done.stderr)
                self.assertFalse(os.path.exists(os.path.join(d, 'out')))

    def test_with_no_form_named_the_forms_are_printed_and_nothing_is_started(self):
        for scope in ([], ['--in-scope']):
            with tempfile.TemporaryDirectory() as d:
                write_fake(d, 'systemd-run', f'touch {d}/asked')
                done = subprocess.run(['sh', SCRIPT, *scope, os.path.join(d, 'out'), *HOW], capture_output=True, text=True, timeout=60, env=kernel_says(d))
                self.assertEqual(done.returncode, 2, (scope, done.stderr))
                self.assertIn('--only <ports | worst:<n> | cause:<name>>', done.stderr)
                self.assertIn('--full "<why>"', done.stderr)
                for name in ('asked', 'out', 'home', '.local'): self.assertFalse(os.path.exists(os.path.join(d, name)), name)

    def test_a_reason_that_is_missing_and_forms_that_do_not_go_together_are_refused(self):
        for args, why in ((['--full', ''], 'takes the reason'), (['--full', '  '], 'takes the reason'), (['--full'], 'takes the reason'), (['--full', '--record'], 'is an option'),
                          (['--only', '18527', '--full', 'why'], 'give one'), (['--only', '18527', '--score-only', '.', 'devtools-linux'], 'takes no few pages'),
                          (['--full', 'why', '--score-only', '.', 'devtools-linux'], 'reads nothing'), (['--full', 'why', '--before', '.'], '--before is for --only')):
            with tempfile.TemporaryDirectory() as d:
                done = subprocess.run(['sh', SCRIPT, '--in-scope', os.path.join(d, 'out'), *HOW, *args], capture_output=True, text=True, timeout=60, env=kernel_says(d), cwd=d)
                self.assertEqual(done.returncode, 2, (args, done.stderr))
                self.assertIn(why, done.stderr, args)
                self.assertFalse(os.path.exists(os.path.join(d, 'out')), args)

    def test_a_batch_that_leaves_no_reading_leaves_its_build_with_none(self):
        """The batches before it, and whatever files the failed one did leave, are not the reading of the build."""
        with tempfile.TemporaryDirectory() as d:
            only_a_summary = 'mkdir -p test-results/announcement-emulator; echo {} > test-results/announcement-emulator/run.json; [ -f ' + d + '/once ] || echo {} > test-results/report.json; touch ' + d + '/once'
            done = self.whole_pass(d, npx=only_a_summary)
            self.assertEqual(done.returncode, 1, done.stdout)
            self.assertIn('left no reading', done.stderr)
            self.assertFalse(os.path.exists(os.path.join(d, 'home', 'readings', 'pass-1', A, 'run.json')))

    def test_a_second_reading_is_refused_while_one_runs_in_another_loop_home(self):
        with tempfile.TemporaryDirectory() as d:
            shared = os.path.join(d, '.local', 'share', 'a11ign'); os.makedirs(shared)
            with open(os.path.join(shared, 'dev-loop-reading.lock'), 'w') as held:
                fcntl.flock(held, fcntl.LOCK_EX)
                done = subprocess.run(['sh', SCRIPT, '--in-scope', os.path.join(d, 'out'), *A_PASS], capture_output=True, text=True, timeout=120, env={**kernel_says(d), 'FROZEN_BIND': ''})
        self.assertEqual(done.returncode, 2, done.stderr)
        self.assertIn('another reading is running', done.stderr)

    def test_a_reading_has_one_worker_to_the_memory_of_a_copy_of_its_share_at_least_2_at_most_8_and_fewer_when_asked_or_when_the_budget_gave_fewer_jobs(self):
        with open(SCRIPT) as f: script = f.read()
        picking = script[script.index('workers_on() {'):script.index('\n}', script.index('pick_workers() {')) + 2]
        picked = lambda share, then='pick_workers', **asked: subprocess.run(['sh', '-c', f'. "{BUDGET}"; CGROUP=/nowhere; cat() {{ echo {share * GIB}; }}\n{picking}\n{then}'], capture_output=True, text=True,
                                                       env={**{k: v for k, v in os.environ.items() if k != 'WORKERS' and not k.startswith('ATOMAUT_')}, 'PATH': path_without_atomaut(), **asked}).stdout.strip()
        self.assertEqual((picked(4), picked(14), picked(16), picked(14, WORKERS='1'), picked(14, WORKERS='16')), ('2', '6', '7', '1', '6'))
        self.assertEqual((picked(36), picked(60), picked(60, ATOMAUT_BUDGET_JOBS='8'), picked(14, ATOMAUT_BUDGET_JOBS='12'), picked(60, ATOMAUT_BUDGET_JOBS='12', WORKERS='5')), ('8', '8', '6', '6', '5'))
        # the batch path here and a round reader's `budget_workers` take the one figure budget.sh names
        other = 'COPY_MIB=4096; '
        self.assertEqual((picked(16, then=other + 'pick_workers'), picked(16, then=other + 'budget_workers', ATOMAUT_BUDGET_JOBS='10', ATOMAUT_BUDGET_MEMORY=str(16 * GIB))), ('4', '4'))

class SpoiledReading(unittest.TestCase):
    """A11-627: a runtime killed at the memory cap left the rest of its worker's pages without predictions, and the pass was scored all the same, 5 to 7 points down."""
    def whole(self, *failures):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, 'run.json')
            with open(path, 'w') as f: json.dump({'workers': [{'failure': failure} if failure else {} for failure in failures]}, f)
            return subprocess.run([sys.executable, os.path.join(os.path.dirname(SCRIPT), 'dev_loop.py'), 'whole', path], capture_output=True, text=True, timeout=60)

    def test_a_reading_whose_runtimes_all_stayed_up_is_whole(self):
        done = self.whole(None, None)
        self.assertEqual((done.returncode, done.stdout), (0, ''))

    def test_a_reading_in_which_a_runtime_was_killed_is_refused_and_says_so(self):
        done = self.whole(None, 'the runtime exited SIGKILL', 'the runtime exited SIGKILL')
        self.assertEqual(done.returncode, 1)
        self.assertIn('2 of the reading', done.stdout)

    def test_a_pass_with_a_spoiled_reading_is_not_scored(self):
        with tempfile.TemporaryDirectory() as d:
            env = kernel_says(d)
            write_fake(d, 'node', 'exit 0')
            write_fake(d, 'npx', 'mkdir -p test-results/announcement-emulator; echo {} > test-results/report.json; echo {} > test-results/announcement-emulator/run.json')
            write_fake(d, 'python3', f'case "$1" in */host_rounds.py) exec "{sys.executable}" "$@" ;; esac\n' 'case "$2" in pages-file) echo /dev/null ;; whole) exit 1 ;; figure) echo SCORED ;; esac\nwhile [ $# -gt 1 ]; do [ "$1" != --out ] || mkdir -p "$2"; shift; done')
            for build in (A, B): os.makedirs(os.path.join(d, 'home', 'projects', build))
            done = subprocess.run(['sh', SCRIPT, '--in-scope', os.path.join(d, 'out'), *A_PASS], capture_output=True, text=True, timeout=120, env={**env, 'WORKERS': '1'})
        self.assertNotEqual(done.returncode, 0)
        self.assertNotIn('SCORED', done.stdout)
        self.assertIn('is spoiled: read it again', done.stderr)


    def test_a_spoiled_reading_made_elsewhere_is_not_scored_either(self):
        with tempfile.TemporaryDirectory() as d:
            env = kernel_says(d)
            write_fake(d, 'python3', f'case "$1" in */host_rounds.py) exec "{sys.executable}" "$@" ;; esac\n' 'case "$2" in pages-file) echo /dev/null ;; whole) exit 1 ;; figure) echo SCORED ;; esac')
            write_fake(d, 'node', 'exit 0')
            for build in (A, B):
                os.makedirs(os.path.join(d, 'readings', build))
                for name in ('report.json', 'run.json'):
                    with open(os.path.join(d, 'readings', build, name), 'w') as f: f.write('{}')
            done = subprocess.run(['sh', SCRIPT, '--in-scope', os.path.join(d, 'out'), *HOW, '--score-only', os.path.join(d, 'readings'), 'devtools-linux'], capture_output=True, text=True, timeout=60, env=env, cwd=d)
        self.assertNotEqual(done.returncode, 0)
        self.assertNotIn('SCORED', done.stdout)
        self.assertIn('is spoiled and is not scored', done.stderr)


class RecordedPass(unittest.TestCase):
    """A11-646: `--record` keeps what a reading is made of beside it, so that replay_pass.sh can score a pass that changes the predictor alone from it. Stand-ins read nothing and write what the real run does."""
    def pass_with(self, d, *options, record=True):
        env = kernel_says(d)
        write_fake(d, 'node', 'exit 0')
        write_fake(d, 'npx', f'echo "${{AE_RECORD:-unset}} ${{AE_RECORD_META:-unset}}" >> {d}/asked; mkdir -p test-results/announcement-emulator; echo {{}} > test-results/report.json; echo {{}} > test-results/announcement-emulator/run.json; '
                             'echo "[]" > test-results/announcement-emulator/records-0.json; [ -z "$AE_RECORD" ] || echo "{}" > "$(echo "$AE_RECORD" | sed s/%p/42/)"')
        listed = json.dumps([{'address': 'a'}])
        batches = '; '.join(f"printf '%s' '{listed}' > \"$5/pages-{n:03}.json\"; echo \"$5/pages-{n:03}.json\"" for n in (0, 1))
        write_fake(d, 'python3', f'case "$1 $2" in */copy_limit.py\\ run) WORKERS="$4"; export WORKERS; shift 7; exec "$@" ;; */copy_limit.py\\ kills) echo 0; exit 0 ;; */host_rounds.py\\ *) exec "{sys.executable}" "$@" ;; esac\n'
                                 f'case "$2" in pages-file) echo /dev/null ;; batches) {batches} ;; meta) echo "{{\\"commit\\":\\"abc\\"}}" ;; index) echo "$3 $5 $6" > {d}/indexed; echo {{}} > "$3/recordings.json" ;; '
                                 'merge) mkdir -p "$3/announcement-emulator"; echo {} > "$3/announcement-emulator/run.json"; echo {} > "$3/report.json" ;; esac\n'
                                 'while [ $# -gt 1 ]; do [ "$1" != --out ] || mkdir -p "$2"; shift; done')
        for build in (A, B): os.makedirs(os.path.join(d, 'home', 'projects', build))
        return subprocess.run(['sh', SCRIPT, '--in-scope', os.path.join(d, 'out'), *A_PASS, *(['--record'] if record else []), *options], capture_output=True, text=True, timeout=120, env={**env, 'WORKERS': '1'})

    def test_each_batch_is_kept_with_its_report_its_summary_its_records_and_the_packed_recording_of_its_runtime(self):
        with tempfile.TemporaryDirectory() as d:
            done = self.pass_with(d)
            self.assertEqual(done.returncode, 0, done.stderr)
            for build in (A, B):
                for batch in ('pages-000', 'pages-001'):
                    kept = os.path.join(d, 'home', 'readings', 'pass-1', build, 'batches', batch)
                    self.assertEqual(sorted(os.listdir(kept)), ['recording-42.jsonl.gz', 'records-0.json', 'report.json', 'run.json'])
                    with open(os.path.join(kept, 'recording-42.jsonl.gz')) as f: self.assertEqual(f.read(), '{}\n')      # as the runtime wrote it: nothing packs it again
            self.assertFalse(os.path.exists(os.path.join(d, 'home', 'batches')))

    def test_a_runtime_is_told_where_to_record_and_what_it_is_recorded_with(self):
        with tempfile.TemporaryDirectory() as d:
            self.pass_with(d)
            with open(os.path.join(d, 'asked')) as f: asked = f.read().split('\n')[0].split(' ', 1)
        self.assertRegex(asked[0], r'/batches/pages-000/recording-%p\.jsonl\.gz$'); self.assertEqual(asked[1], '{"commit":"abc"}')

    def test_the_pass_is_indexed_with_its_builds_and_the_loop_points_at_it(self):
        with tempfile.TemporaryDirectory() as d:
            self.pass_with(d)
            with open(os.path.join(d, 'indexed')) as f: readings, first, second = f.read().split()
            self.assertRegex(readings, r'/home/readings/unfinished/pass-1-[^/]+$'); self.assertEqual((first, second), (f'{A}=1.66.0', f'{B}=1.65.2'))
            readings = os.path.join(d, 'home', 'readings', 'pass-1')      # linked once the reading has its name
            self.assertEqual(os.readlink(os.path.join(d, 'home', 'recordings', 'current')), readings)
            self.assertTrue(os.path.exists(os.path.join(readings, 'recordings.json')))

    def test_a_pass_without_record_records_nothing_and_keeps_no_batch(self):
        with tempfile.TemporaryDirectory() as d:
            done = self.pass_with(d, record=False)
            self.assertEqual(done.returncode, 0, done.stderr)
            with open(os.path.join(d, 'asked')) as f: self.assertEqual(set(f.read().split()), {'unset'})
            self.assertFalse(os.path.exists(os.path.join(d, 'home', 'readings', 'pass-1', A, 'batches')))
            self.assertFalse(os.path.exists(os.path.join(d, 'home', 'recordings')))

    def test_a_pass_that_only_scores_has_no_runtime_to_record_and_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            done = subprocess.run(['sh', SCRIPT, '--in-scope', os.path.join(d, 'out'), *HOW, '--record', '--score-only', d, 'devtools-linux'], capture_output=True, text=True, timeout=60, env=kernel_says(d), cwd=d)
        self.assertEqual(done.returncode, 2); self.assertIn('--record is for a pass that reads', done.stderr)


class PagesReadAFewAtATime(unittest.TestCase):
    """A11-627: a tab and a runtime keep what they grew to, so the walk to the fleet's cap is read a few pages to a run and the runs joined."""
    def test_the_pages_are_split_in_order_into_files_of_the_size_asked(self):
        with tempfile.TemporaryDirectory() as d:
            pages = os.path.join(d, 'pages.json')
            with open(pages, 'w') as f: json.dump({'sample': [{'address': a} for a in 'abcde']}, f)
            names = dl.write_batches(pages, 2, d)
            def addresses(name):
                with open(name) as f: return [p['address'] for p in json.load(f)]
            self.assertEqual([addresses(n) for n in names], [['a', 'b'], ['c', 'd'], ['e']])

    def test_only_narrows_the_pages_to_the_ports_asked_and_refuses_a_port_the_set_does_not_hold(self):
        with tempfile.TemporaryDirectory() as d:
            pages = os.path.join(d, 'pages.json')
            listed = {'sample': [{'address': f'http://capture-host:{port}/'} for port in (18500, 18505, 18527)] + [{'address': 'https://live/'}]}
            def narrowed(ports):
                with open(pages, 'w') as f: json.dump(listed, f)
                with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()) as said: status = dl.main(['only', pages, ports])
                with open(pages) as f: return status, [p['address'][-6:-1] for p in json.load(f)['sample']], said.getvalue()
            self.assertEqual(narrowed('18527,18500')[:2], (0, ['18500', '18527']))
            status, kept, said = narrowed('18527,18999')
            self.assertEqual((status, len(kept)), (2, 4))
            self.assertIn('18999', said)

    def test_runs_are_joined_into_one_report_and_summary_and_a_failed_runtime_is_still_told(self):
        runs = [{'label': 'x', 'wallMs': 5, 'tests': 2, 'workers': [{'startup': 1}]}, {'label': 'x', 'wallMs': 7, 'tests': 1, 'workers': [{'failure': 'SIGKILL'}]}]
        suites = [{'title': name} for name in 'abc']
        report, run = dl.merge_runs([{'config': 1, 'suites': suites[:1]}, {'config': 2, 'suites': suites[1:]}], runs)
        self.assertEqual((report, run['wallMs'], run['tests'], len(run['workers'])), ({'config': 1, 'suites': suites}, 12, 3, 2))
        self.assertEqual(dl.broken_runtimes(run), ['SIGKILL'])


class TheTestsOfNow(unittest.TestCase):
    """A11-627: a project's copy of sample-suite was made with the project and never again, so that a changed test was not the one read."""
    def test_a_project_made_earlier_gets_the_tests_of_now_and_keeps_what_is_its_own(self):
        with tempfile.TemporaryDirectory() as d:
            suite, project = os.path.join(d, 'suite'), os.path.join(d, 'project')
            def write(path, text):
                os.makedirs(os.path.dirname(path), exist_ok=True)
                with open(path, 'w') as f: f.write(text)
            def read(*parts):
                with open(os.path.join(project, *parts)) as f: return f.read()
            write(os.path.join(suite, 'tests', 'corpus', 'walk.ts'), 'new'); write(os.path.join(suite, 'base.config.ts'), 'new'); write(os.path.join(suite, 'package.json'), 'the suite\'s')
            write(os.path.join(project, 'tests', 'corpus', 'walk.ts'), 'old'); write(os.path.join(project, 'tests', 'gone.spec.ts'), 'old'); write(os.path.join(project, 'package.json'), 'the project\'s')
            dl.copy_suite(suite, project)
            self.assertEqual((read('tests', 'corpus', 'walk.ts'), read('base.config.ts'), read('package.json')), ('new', 'new', 'the project\'s'))
            self.assertFalse(os.path.exists(os.path.join(project, 'tests', 'gone.spec.ts')))


class SplitReport(unittest.TestCase):
    def test_only_the_pages_asked_for_stay_in_a_nested_report(self):
        spec = lambda a: {'title': f'keyboard walk of {a}', 'tests': []}
        report = {'config': {'version': '1'}, 'suites': [{'title': 'corpus.spec.ts', 'specs': [spec('https://a/'), spec('https://b/')], 'suites': [{'title': 'inner', 'specs': [spec('https://c/')]}]}, {'title': 'other', 'specs': [spec('https://d/')]}]}
        kept = dl.split_report(report, ['https://b/', 'https://c/'])
        found = [s['title'] for suite in kept['suites'] for s in suite['specs'] + [x for n in suite['suites'] for x in n['specs']]]
        self.assertEqual(found, ['keyboard walk of https://b/', 'keyboard walk of https://c/'])
        self.assertEqual(kept['config'], {'version': '1'})


class Figure(unittest.TestCase):
    def test_a_reading_is_summed_over_its_rounds_with_each_round_s_own_figure_kept(self):
        rounds = [('r2', [bar(A, 'devtools-linux', 80, 100, [('unexplained, stops', 5, 'https://a/')], pages=2)]), ('r3', [bar(A, 'devtools-linux', 160, 200, [('unexplained, stops', 7, 'https://b/')], pages=3)])]
        row = dl.dev_figure(rounds)[0]
        self.assertEqual((row['agreed'], row['units'], row['pages']), (240, 300, 5))
        self.assertEqual(row['rounds'], {'r2': {'agreed': 80, 'units': 100, 'pages': 2}, 'r3': {'agreed': 160, 'units': 200, 'pages': 3}})
        self.assertEqual(row['classes'], [{'group': 'unexplained, stops', 'count': 12, 'pages': {'https://a/': 5, 'https://b/': 7}}])

    def test_a_figure_of_exactly_93_percent_meets_the_bar_and_one_unit_under_does_not(self):
        self.assertTrue(reading(A, 93, 100)['figureMet']); self.assertFalse(reading(A, 929, 1000)['figureMet'])

    def test_a_class_of_exactly_1_5_percent_is_not_over_it_and_one_unit_more_is(self):
        self.assertTrue(reading(A, 970, 1000, [('c', 15, 'p')])['classMet'])
        self.assertFalse(reading(A, 970, 1000, [('c', 16, 'p')])['classMet'])

    def test_the_classes_over_2_percent_are_counted_beside_those_over_1_5(self):
        r = reading(A, 900, 1000, [('a', 25, 'p'), ('b', 17, 'p'), ('c', 5, 'p')])
        self.assertEqual([c['group'] for c in r['over']], ['a', 'b']); self.assertEqual([c['group'] for c in r['overProduction']], ['a'])

    def test_the_top_causes_are_the_largest_first_and_ten_at_most(self):
        r = reading(A, 500, 1000, [(f'c{i:02d}', i + 1, 'p') for i in range(15)])
        self.assertEqual(len(r['top']), 10); self.assertEqual(r['top'][0]['group'], 'c14')

    def test_the_text_begins_by_saying_they_are_development_figures_on_seen_pages(self):
        text = dl.figure_text([reading(A, 90, 100)])
        self.assertTrue(text.startswith('Development figure on SEEN pages')); self.assertIn('never the production figure', text.splitlines()[0])

    def test_the_text_names_each_reading_its_rounds_and_the_classes_over_the_bar(self):
        text = dl.figure_text([reading(A, 90, 100, [('no counterpart, links', 4, 'https://a/')])])
        self.assertIn(f'{A} devtools-linux: 90 of 100 units = 90.0% against 93%: not met', text)
        self.assertIn('by round: r 90.0% (90/100)', text)
        self.assertIn('over 1.5%: `no counterpart, links` 4 units = 4.0%, on https://a/ (4)', text)

    def test_the_bar_is_met_only_when_every_reading_meets_the_figure_and_the_class_bar(self):
        good, bad = reading(A, 95, 100), reading(B, 90, 100)
        self.assertTrue(dl.met([good])); self.assertFalse(dl.met([good, bad])); self.assertFalse(dl.met([]))
        self.assertFalse(dl.met([reading(A, 950, 1000, [('c', 20, 'p')])]))

    def test_the_figure_command_writes_the_json_and_the_text_beside_each_other(self):
        with tempfile.TemporaryDirectory() as d:
            with mock.patch.object(dl.records, 'bars', side_effect=lambda path: [bar(A, 'devtools-linux', 90, 100)]):
                text = dl.figure_command(d, [('r2', 'x'), ('r3', 'y')])
            saved = dl.load(os.path.join(d, 'dev-figure.json'))
            with open(os.path.join(d, 'dev-figure.txt')) as f: printed = f.read()
        self.assertEqual(printed.strip(), text); self.assertEqual(saved['readings'][0]['agreed'], 180); self.assertFalse(saved['met']); self.assertIn('SEEN', saved['note'])


class SetsAndExcludedUnits(unittest.TestCase):
    """A11-761: the figure of the development set and of the retired exam are told apart and combined, and the units outside the figure are counted beside each."""
    ROUNDS = [('dev', [{**bar(A, 'devtools-linux', 90, 100, differs={'units': 3, 'agreed': 2, 'pages': 1}), 'unfinishedSweeps': {'units': 4, 'agreed': 1, 'pages': 1}}]),
              ('exam', [{**bar(A, 'devtools-linux', 45, 50, pages=2, differs={'units': 5, 'agreed': 5, 'pages': 1}), 'unfinishedSweeps': {'units': 7, 'agreed': 0, 'pages': 2}}])]

    def test_the_units_outside_the_figure_are_summed_over_the_rounds(self):
        row = dl.dev_figure(self.ROUNDS)[0]
        self.assertEqual((row['fleetDiffers'], row['unfinishedSweeps']), (8, 11))

    def test_a_round_made_before_the_unfinished_rule_counts_none(self):
        self.assertEqual(dl.dev_figure([('r', [bar(A, 'devtools-linux', 9, 10)])])[0]['unfinishedSweeps'], 0)

    def test_each_set_has_its_own_figure_beside_the_combined_one(self):
        row = dl.with_sets(dl.dev_figure(self.ROUNDS), {'exam': 'exam 4'})[0]
        self.assertEqual(row['sets'], {'development': {'agreed': 90, 'units': 100, 'pages': 1}, 'exam 4': {'agreed': 45, 'units': 50, 'pages': 2}})
        self.assertEqual((row['agreed'], row['units']), (135, 150))

    def test_the_units_of_failed_probes_are_counted_and_said(self):
        found = dl.dev_figure([('r', [{**bar(A, 'devtools-linux', 9, 10), 'failedProbes': {'units': 6, 'agreed': 1, 'pages': 1}}])])
        self.assertEqual(found[0]['failedProbes'], 6)
        self.assertIn('6 units of channels a probe of ours failed on (`probe-failed`)', dl.figure_text(found))

    def test_the_text_says_each_sets_figure_the_combined_one_and_the_counts_outside(self):
        text = dl.figure_text(dl.with_sets(dl.dev_figure(self.ROUNDS), {'exam': 'exam 4'}))
        self.assertIn('by set: development 90.0% (90/100, 1 pages), exam 4 90.0% (45/50, 2 pages), combined 90.0%', text)
        self.assertIn('outside the figure, counted: 8 units `fleet-differs` (the fleet\'s two captures disagree), 11 units of sweeps the fleet did not finish (`unfinished-sweep`)', text)

    def test_a_reading_of_one_set_says_nothing_apart(self):
        self.assertNotIn('by set:', dl.figure_text(dl.with_sets(dl.dev_figure(self.ROUNDS[:1]), {})))

    def test_the_figure_command_takes_the_sets_and_saves_them(self):
        with tempfile.TemporaryDirectory() as d:
            with mock.patch.object(dl.records, 'bars', side_effect=lambda path: dict(self.ROUNDS)[path]):
                text = dl.figure_command(d, [('dev', 'dev'), ('exam', 'exam')], set_of={'exam': 'exam 4'})
            saved = dl.load(os.path.join(d, 'dev-figure.json'))
        self.assertIn('exam 4 90.0% (45/50, 2 pages)', text); self.assertEqual(sorted(saved['readings'][0]['sets']), ['development', 'exam 4'])


class SweepPlans(unittest.TestCase):
    """A11-809: a reading walks the lists the fleet stopped on `budget` under the step plan its record holds, or they leave the figure."""
    PLAN = [{'event': 'sweepStepPlan', 'fromCensus': True, 'caps': {'link': 49}}, {'event': 'sweep', 'type': 'link', 'prevStop': 'budget', 'forward': 'fromHere'}]

    def round_with(self, d, name, address, diagnostics):
        folder = write_round(d, name, [address]); kept = os.path.join(d, name + '-records'); os.makedirs(os.path.join(kept, dl.records.PENDING))
        for n in dl.records.names_of(address):
            with open(os.path.join(kept, n), 'w') as f: json.dump({'status': 200, 'capture': {'diagnostics': diagnostics}}, f)
        with open(os.path.join(kept, dl.records.PENDING, 'fj-20261217T000000Z-abc123.json'), 'w') as f: json.dump({'job': 'fj-20261217T000000Z-abc123', 'submittedAt': '2026-12-17T00:00:00Z', 'names': {address: dict(enumerate(dl.records.names_of(address)))}}, f)
        dl.records.pack(kept, folder)
        return folder

    def command(self, d, rounds, *more):
        pages = os.path.join(d, 'pages.json'); out = os.path.join(d, 'plans.json')
        dl.write_json(pages, dl.dev_pages(rounds))
        done = subprocess.run([sys.executable, os.path.join(os.path.dirname(SCRIPT), 'dev_loop.py'), 'sweep-plans', pages, out, *rounds, *more], capture_output=True, text=True)
        self.assertEqual(done.returncode, 0, done.stderr)
        return dl.load(out) if os.path.exists(out) else None

    def test_the_file_holds_the_plan_of_a_page_with_one_under_the_address_the_browser_opens(self):
        with tempfile.TemporaryDirectory() as d:
            rounds = [self.round_with(d, 'planned', 'http://capture-host:18600/', self.PLAN), self.round_with(d, 'older', 'http://capture-host:18100/', [])]
            self.assertEqual(self.command(d, rounds, '--bind', '10.1.2.3'), {'http://10.1.2.3:18600/': {'caps': {'link': 49}, 'forward': {'link': 'fromHere'}}})

    def test_no_file_is_written_for_rounds_with_no_plan(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertIsNone(self.command(d, [self.round_with(d, 'older', 'http://capture-host:18100/', [])]))


class PlanSweeps(unittest.TestCase):
    """dev_loop.sh's plan_sweeps, run alone: a pass whose readings folder is there was read, so a reading that fails must not have left one."""
    def test_the_readings_folder_is_not_made_before_there_is_a_reading(self):
        with open(SCRIPT, encoding='utf-8') as f: function = f.read().split('plan_sweeps() {', 1)[1].split('\n}\n', 1)[0]
        with tempfile.TemporaryDirectory() as d:
            here = os.path.join(d, 'here'); os.makedirs(here)
            with open(os.path.join(here, 'dev_loop.py'), 'w') as f: f.write('import sys; open(sys.argv[3], "w").write("{}")\n')
            script = f'plan_sweeps() {{{function}\n}}\nHERE={here}; HOME_DIR={d}/home; READINGS={d}/home/readings/pass-7; PRIMARY_DIRS=a; BIND=; PAGES=p\nplan_sweeps\necho "$AE_SWEEP_PLANS"'
            done = subprocess.run(['sh', '-c', script], capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertTrue(os.path.isfile(done.stdout.strip()), done.stdout)
            self.assertFalse(os.path.exists(os.path.join(d, 'home', 'readings', 'pass-7')))


class Share(unittest.TestCase):
    """A11-809: the second number of a pass, the share of the fleet's units that are in the figure."""
    def agreement(self, held_out, build, reading, kinds):
        folder = os.path.join(held_out, build, reading); os.makedirs(folder)
        dl.write_json(os.path.join(folder, 'agreement.json'), {'rows': [{'kind': k} for k in kinds]})

    def test_every_kind_of_the_fleets_units_is_counted_once_and_no_other_row_is(self):
        with tempfile.TemporaryDirectory() as d:
            self.agreement(d, 'b', 'devtools-linux', [*dl.sweep_plans.UNIT_KINDS, 'fleet-vs-fleet', 'passive-vs-passive'])
            self.agreement(d, 'b', 'devtools-linux-second', ['fleet-vs-passive'] * 5)
            self.assertEqual(dl.all_units(d), {'b': {'devtools-linux': 10}})

    def scored(self, d, name, units, every):
        folder = os.path.join(d, name); os.makedirs(folder)
        dl.write_json(os.path.join(folder, dl.ALL_UNITS), {'b': {'devtools-linux': every}})
        return dl.with_all_units([bar('b', 'devtools-linux', units, units)], folder)

    def test_the_share_is_told_for_each_set_and_for_both_together(self):
        with tempfile.TemporaryDirectory() as d:
            rounds = [('dev', self.scored(d, 'dev', 60, 80)), ('exam', self.scored(d, 'exam', 40, 120))]
            readings, _, text = dl.figures_of(rounds, set_of={'exam': 'exam'})
        self.assertIn("100 of the fleet's 200 units = 50.0% in the figure", text)
        self.assertIn("40 of the fleet's 120 units = 33.3% in the figure", text)
        self.assertEqual((readings[0]['allUnits'], readings[0]['sets']['development']['allUnits']), (200, 80))

    def test_a_sum_with_a_round_that_has_no_count_tells_no_share(self):
        with tempfile.TemporaryDirectory() as d:
            readings, _, text = dl.figures_of([('dev', self.scored(d, 'dev', 60, 80)), ('old', [bar('b', 'devtools-linux', 1, 1)])])
        self.assertNotIn('allUnits', readings[0])
        self.assertNotIn('in the figure', text)

    def figures(self, agreed, units, every):
        one = reading('160', agreed, units)
        return [{**one, 'allUnits': every}]

    def test_a_fix_that_raises_the_figure_by_taking_units_out_of_it_is_dropped(self):
        keep, reasons = dl.keep_decision(self.figures(90, 100, 200), self.figures(89, 95, 200))
        self.assertFalse(keep)
        self.assertEqual(reasons, ["160 devtools-linux: the share of the fleet's units in the figure fell (50.0% -> 47.5%, 100 -> 95 units)"])

    def test_a_fix_that_loses_a_page_from_the_comparison_is_dropped(self):
        before = self.figures(90, 100, 200); after = self.figures(89, 95, 190)
        before[0]['pages'], after[0]['pages'] = 10, 9
        self.assertEqual(dl.keep_decision(before, after), (False, ['160 devtools-linux: fewer pages are compared (10 -> 9): the units of a page that is not compared are in neither number']))

    def test_the_same_share_and_a_higher_figure_is_kept(self):
        self.assertEqual(dl.keep_decision(self.figures(90, 100, 200), self.figures(91, 100, 200)), (True, []))


class PrimaryAndSecondary(unittest.TestCase):
    ROUNDS = [('r4', [bar(A, 'devtools-linux', 90, 100)]), ('r2', [bar(A, 'devtools-linux', 50, 100)])]

    def test_a_round_that_is_secondary_is_not_in_the_readings_a_fix_is_judged_on(self):
        primary, secondary, _ = dl.figures_of(self.ROUNDS, ['r2'])
        self.assertEqual([(r['agreed'], r['units']) for r in primary], [(90, 100)])
        self.assertEqual([(r['agreed'], r['units']) for r in secondary], [(50, 100)])

    def test_with_no_secondary_round_every_round_is_primary_as_before(self):
        primary, secondary, text = dl.figures_of(self.ROUNDS)
        self.assertEqual([(r['agreed'], r['units']) for r in primary], [(140, 200)]); self.assertEqual(secondary, [])
        self.assertNotIn('SECONDARY', text)

    def test_the_text_says_which_set_is_which_and_that_the_secondary_never_judges_a_fix(self):
        text = dl.figures_of(self.ROUNDS, ['r2'])[2]
        self.assertTrue(text.startswith('Development figure on SEEN pages'))
        self.assertLess(text.index('PRIMARY set (r4)'), text.index('SECONDARY set (r2)'))
        self.assertIn('never used to accept or reject a fix', text)

    def test_the_figure_is_met_on_the_primary_set_whatever_the_secondary_reads(self):
        primary, _, _ = dl.figures_of([('r4', [bar(A, 'devtools-linux', 95, 100)]), ('r2', [bar(A, 'devtools-linux', 10, 100)])], ['r2'])
        self.assertTrue(dl.met(primary))


class Keep(unittest.TestCase):
    def test_a_fix_is_kept_when_one_linux_build_rises_and_neither_falls(self):
        before = [reading(A, 900, 1000), reading(B, 900, 1000)]
        keep, why = dl.keep_decision(before, [reading(A, 910, 1000), reading(B, 900, 1000)])
        self.assertTrue(keep); self.assertEqual(why, [])

    def test_a_fix_is_dropped_when_the_figure_falls_on_either_linux_build(self):
        before = [reading(A, 900, 1000), reading(B, 900, 1000)]
        keep, why = dl.keep_decision(before, [reading(A, 950, 1000), reading(B, 899, 1000)])
        self.assertFalse(keep); self.assertIn(f'{B} devtools-linux fell by 0.10 points', why)

    def test_a_fix_is_dropped_when_the_figure_rises_on_neither(self):
        before = [reading(A, 900, 1000)]
        keep, why = dl.keep_decision(before, [reading(A, 900, 1000)])
        self.assertFalse(keep); self.assertIn('the figure rose on no Linux build', why)

    def test_a_class_that_rises_by_more_than_the_band_drops_the_fix_and_one_that_rises_by_the_band_does_not(self):
        before = [reading(A, 900, 1000, [('c', 10, 'p')])]
        at_band = dl.keep_decision(before, [reading(A, 920, 1000, [('c', 16, 'p')])])      # 1.0% -> 1.6%: 0.6 points
        over = dl.keep_decision(before, [reading(A, 920, 1000, [('c', 17, 'p')])])
        self.assertTrue(at_band[0]); self.assertFalse(over[0]); self.assertIn(f'{A} devtools-linux: class `c` rose by 0.70 points (more than 0.6)', over[1])

    def test_a_class_that_is_new_counts_from_zero(self):
        keep, why = dl.keep_decision([reading(A, 900, 1000)], [reading(A, 920, 1000, [('new', 8, 'p')])])
        self.assertFalse(keep); self.assertIn(f'{A} devtools-linux: class `new` rose by 0.80 points (more than 0.6)', why)

    def test_the_share_of_a_class_is_of_the_reading_s_own_units(self):
        before = [reading(A, 900, 1000, [('c', 10, 'p')])]
        keep, _ = dl.keep_decision(before, [reading(A, 1800, 2000, [('c', 20, 'p')])])      # 1.0% -> 1.0%, and the figure the same: no rise
        self.assertFalse(keep)

    def test_a_figure_with_no_linux_reading_in_both_is_not_kept(self):
        keep, why = dl.keep_decision([reading(A, 90, 100, name='devtools-macos')], [reading(A, 95, 100, name='devtools-macos')])
        self.assertFalse(keep); self.assertEqual(why, ['no Linux reading is in both figures'])

    def test_a_margin_under_three_tenths_of_a_point_asks_for_a_second_reading_and_one_of_three_tenths_does_not(self):
        before = [reading(A, 900, 1000)]
        self.assertTrue(dl.decided_narrowly(before, [reading(A, 902, 1000)])); self.assertTrue(dl.decided_narrowly(before, [reading(A, 898, 1000)]))
        self.assertFalse(dl.decided_narrowly(before, [reading(A, 903, 1000)])); self.assertFalse(dl.decided_narrowly(before, [reading(A, 897, 1000)]))

    def test_the_mean_of_two_runs_averages_the_counts_of_each_reading_and_class(self):
        one, two = [reading(A, 900, 1000, [('c', 10, 'p')])], [reading(A, 910, 1000, [('c', 20, 'p')])]
        mean = dl.mean_figure(one, two)[0]
        self.assertEqual((mean['agreed'], mean['units']), (905, 1000)); self.assertEqual([(c['group'], c['count']) for c in mean['classes']], [('c', 15)])


class KeepCommand(unittest.TestCase):
    def write(self, directory, name, readings):
        path = os.path.join(directory, name)
        with open(path, 'w') as f: json.dump({'readings': readings}, f)
        return path

    def test_with_a_second_run_the_fix_is_judged_on_the_mean_of_the_two(self):
        with tempfile.TemporaryDirectory() as d:
            before = self.write(d, 'b.json', [reading(A, 900, 1000)])
            first, second = self.write(d, '1.json', [reading(A, 905, 1000)]), self.write(d, '2.json', [reading(A, 895, 1000)])
            self.assertEqual(dl.main(['keep', before, first]), 0)      # one run alone rose
            self.assertEqual(dl.main(['keep', before, first, second]), 1)      # the mean did not

    def test_a_second_run_is_asked_for_only_under_three_tenths_of_a_point(self):
        with tempfile.TemporaryDirectory() as d:
            before = self.write(d, 'b.json', [reading(A, 900, 1000)])
            for agreed, asked in ((902, True), (905, False)):
                said = io.StringIO()
                with contextlib.redirect_stdout(said): dl.main(['keep', before, self.write(d, 'after.json', [reading(A, agreed, 1000)])])
                self.assertEqual('mean of two runs' in said.getvalue(), asked, agreed)


class FiguresOfDifferentRounds(unittest.TestCase):
    def test_they_are_not_compared(self):
        """A figure of rounds 2 and 3 beside one of round 4 moves by the pages alone, and says nothing of a fix."""
        of = lambda name, agreed: [dl.reading_summary(dl.sum_readings([(name, [bar(A, 'devtools-linux', agreed, 1000)])])[(A, 'devtools-linux')])]
        keep, reasons = dl.keep_decision(of('agreement-round-2', 700), of('agreement-round-4', 900))
        self.assertFalse(keep)
        self.assertEqual(reasons, ['the figures are of different rounds (agreement-round-2; agreement-round-4): they are not compared'])


class Table(unittest.TestCase):
    def test_a_row_gives_each_linux_build_before_and_after_and_the_classes_over_both_bars(self):
        before = [reading(A, 900, 1000), reading(B, 800, 1000), reading(A, 10, 100, name='devtools-macos')]
        after = [reading(A, 910, 1000, [('a', 25, 'p'), ('b', 17, 'p')]), reading(B, 810, 1000)]
        row = dl.table_row(1, 'links', '#1', before, after, '8', '17 min')
        self.assertEqual(row, '| 1 | links | #1 | 90.0% -> 91.0% | 80.0% -> 81.0% | 160: 2 (1), 159: 0 (0) | 8, 17 min |')

    def test_pass_0_has_no_figure_before_it(self):
        self.assertEqual(dl.table_row(0, 'the baseline', '#1', None, [reading(A, 900, 1000), reading(B, 800, 1000)], '4', '20 min'), '| 0 | the baseline | #1 | 90.0% | 80.0% | 160: 0 (0), 159: 0 (0) | 4, 20 min |')

    def test_a_build_that_was_not_read_says_so(self):
        self.assertIn('| not read |', dl.table_row(2, 'x', '#2', None, [reading(A, 90, 100)], '8', '1 min'))


if __name__ == '__main__': unittest.main()
