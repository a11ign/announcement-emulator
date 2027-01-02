"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement   (from the repository root)

A11-941: the follower moves the shared frozen-pages server to main only when what the server runs has changed and nothing uses it, and says that it waits. Each test has a source repository and a service checkout of its own, a real
server on 127.0.0.1 and ephemeral ports started by a stand-in systemctl, stand-ins for `fleet` and `journalctl`, and a temporary HOME: none touches the shared service, this host's reading lock or the fleet. Where a user systemd runs
(the agents host, and CI's runner) one more test runs the real units, as a test instance of its own."""
import contextlib, datetime, fcntl, io, json, os, shutil, signal, subprocess, sys, tempfile, time, unittest, urllib.request
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import follow_service as follow
import held_ports
import test_frozen_pages_service as service

REPO = service.REPO
SCRIPT = os.path.join(HERE, 'frozen_pages.sh')
SHARED = ('middleware/agreement', 'q3', 'middleware/runtime', 'emu/paths.py')
# an edit of the served code that changes what a page gets: the clock script gains a mark
CHANGE_WHAT_IS_SERVED = ('frozen_pages.py', "'globalThis.Date=F;'", "'globalThis.Date=F;/*moved*/'")


def git(where, *args): return subprocess.run(['git', '-C', where, '-c', 'user.name=t', '-c', 'user.email=t@example.test', *args], capture_output=True, text=True, check=True).stdout.strip()


def make_source(path):
    """A repository holding this working tree's code, as `main`."""
    listed = subprocess.run(['git', '-C', REPO, 'ls-files', '-co', '--exclude-standard', *SHARED], capture_output=True, text=True, check=True).stdout.splitlines()
    for name in (n for n in listed if n.endswith(('.py', '.sh', '.in'))):
        os.makedirs(os.path.join(path, os.path.dirname(name)), exist_ok=True)
        shutil.copy(os.path.join(REPO, name), os.path.join(path, name))
    with open(os.path.join(path, '.gitignore'), 'w') as f: f.write('__pycache__/\n')
    git(path, 'init', '--quiet', '-b', 'main'); git(path, 'add', '-A'); git(path, 'commit', '--quiet', '-m', 'the code')


def edit(source, name, old, new):
    """Commits one replacement in a file of middleware/agreement; the new commit."""
    path = os.path.join(source, 'middleware', 'agreement', name)
    with open(path) as f: text = f.read()
    assert old in text, (name, old)
    with open(path, 'w') as f: f.write(text.replace(old, new, 1))
    git(source, 'commit', '--quiet', '-am', f'edit {name}')
    return git(source, 'rev-parse', 'HEAD')


def stub(folder, name, body):
    path = os.path.join(folder, name)
    with open(path, 'w') as f: f.write('#!/bin/sh\n' + body)
    os.chmod(path, 0o755)


class Following(unittest.TestCase):
    HOME = 'home'
    SERVE_OPTIONS = ''

    def add_homes(self): pass

    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup); self.root = d.name
        self.source, self.checkout, self.home, self.bin = (self.path(n) for n in ('source', 'checkout', self.HOME, 'bin'))
        for folder in (self.source, self.home, self.bin): os.makedirs(folder)
        make_source(self.source)
        self.add_homes()
        subprocess.run(['git', 'clone', '--quiet', self.source, self.checkout], check=True)
        service.make_snapshots(self.home)
        with open(self.path('service.env'), 'w') as f: f.write(f'FROZEN_HOME={self.home}\nFROZEN_BIND=127.0.0.1\nFROZEN_BASE_PORT=0\n')
        self.options = {'checkout': self.checkout, 'ref': 'origin/main', 'env_file': self.path('service.env'), 'unit': self.path('units', 'pages.service'), 'follow_unit': self.path('units', 'pages-follow.service'),
                        'drop_in': self.path('units', 'control.service.d', 'pages.conf'), 'lock': self.path('reading.lock'), 'state': self.path('state.json'), 'fleet': 'fleet', 'quiet_seconds': '300', 'path': os.environ['PATH']}
        self.stand_ins()
        self.enterContext(mock.patch.dict(os.environ, {'PATH': self.bin + os.pathsep + os.environ['PATH'], 'HOME': self.root}))
        self.addCleanup(self.stop_server)
        self.assertEqual(self.call('write-units')[0], 0)
        subprocess.run(['systemctl', '--user', 'restart', 'pages.service'], check=True)
        self.wait(lambda: self.served().get('server'), 'the first server')
        self.first = self.head()
        os.remove(self.path('systemctl.log'))

    def path(self, *parts): return os.path.join(self.root, *parts)

    def stand_ins(self):
        server = f'{self.checkout}/middleware/agreement/frozen_pages.py'
        stub(self.bin, 'systemctl', f'''if [ "$2" = is-active ]; then cat "{self.root}/active" 2>/dev/null || echo active; exit 0; fi
echo "$@" >> "{self.root}/systemctl.log"
[ "$2" = restart ] || exit 0
[ ! -f "{self.root}/server.pid" ] || kill "$(cat "{self.root}/server.pid")" 2>/dev/null || true
"{sys.executable}" "{server}" serve "{self.home}/snapshots" --bind 127.0.0.1 --base-port 0 --out "{self.home}/serve.json" {self.SERVE_OPTIONS.format(checkout=self.checkout)} > "{self.root}/server.log" 2>&1 < /dev/null &
echo $! > "{self.root}/server.pid"
''')
        # what `fleet` and `journalctl` answer is a file of each, and a missing file is a command that fails
        stub(self.bin, 'fleet', f'''if [ "$1 $2" = "job list" ]; then
  echo x >> "{self.root}/job-lists"
  if [ -f "{self.root}/jobs-later" ] && [ "$(wc -l < "{self.root}/job-lists")" -gt 2 ]; then cat "{self.root}/jobs-later"; exit; fi
  cat "{self.root}/jobs-$4"
else cat "{self.root}/leases"; fi
''')
        stub(self.bin, 'journalctl', f'cat "{self.root}/journal"\n')
        for name, text in (('jobs-queued', '[]'), ('jobs-running', '[]'), ('leases', '{"leases": []}'), ('journal', 'Started the server.\n')): self.answer(name, text)

    def answer(self, name, text):
        with open(self.path(name), 'w') as f: f.write(text)

    def stop_server(self):
        try:
            with open(self.path('server.pid')) as f: os.kill(int(f.read()), signal.SIGKILL)
        except (OSError, ValueError): pass

    def call(self, command='run'):
        """(exit code, what it said) of the follower."""
        said = io.StringIO()
        with contextlib.redirect_stdout(said):
            code = follow.main([command, *(part for name, value in self.options.items() for part in (f'--{name.replace("_", "-")}', value))])
        return code, said.getvalue()

    def served(self):
        try:
            with open(os.path.join(self.home, 'serve.json')) as f: return json.load(f)
        except (OSError, ValueError): return {}

    def page(self):
        with urllib.request.urlopen(self.served()['pages'][0]['url'], timeout=5) as r: return r.read()

    def wait(self, condition, what, seconds=30):
        deadline = time.monotonic() + seconds
        while time.monotonic() < deadline:
            if condition(): return
            time.sleep(0.1)
        self.fail(f'{what} did not happen within {seconds} s')

    def head(self): return git(self.checkout, 'rev-parse', 'HEAD')

    def systemctl_calls(self):
        if not os.path.exists(self.path('systemctl.log')): return []
        with open(self.path('systemctl.log')) as f: return f.read().splitlines()

    def restarts(self): return sum(1 for call in self.systemctl_calls() if ' restart ' in call)

    def state(self):
        with open(self.path('state.json')) as f: return json.load(f)

    def assert_nothing_moved(self):
        self.assertEqual((self.systemctl_calls(), self.head(), self.served()['server']['commit']), ([], self.first, self.first))


class Waiting(Following):
    def setUp(self):
        super().setUp()
        self.target = edit(self.source, *CHANGE_WHAT_IS_SERVED)

    def assert_waits_for(self, use):
        code, said = self.call()
        self.assertEqual(code, 0, said)
        self.assertIn(f'waiting since {self.state()["since"]} to move {self.first[:8]} to {self.target[:8]}: {use}', said)
        self.assertEqual((self.state()['from'], self.state()['to']), (self.first, self.target))
        self.assert_nothing_moved()

    def test_it_waits_while_somebody_has_stopped_the_service(self):
        self.answer('active', 'inactive\n'); self.assert_waits_for('the service is inactive')

    def test_it_waits_for_a_queued_fleet_job(self):
        self.answer('jobs-queued', '[{"id": "fj-queued"}]'); self.assert_waits_for('fleet job fj-queued')

    def test_it_waits_for_a_running_fleet_job(self):
        self.answer('jobs-running', '[{"id": "fj-running"}]'); self.assert_waits_for('fleet job fj-running')

    def test_it_waits_for_a_leased_box(self):
        self.answer('leases', '{"leases": [{"label": "A11-1", "boxes": ["a11y-worker-15"]}]}'); self.assert_waits_for('a lease on a11y-worker-15 (A11-1)')

    def test_it_waits_for_a_reading_that_holds_the_lock(self):
        with open(self.path('reading.lock'), 'w') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            self.assert_waits_for('a reading holds the reading lock')

    def test_it_waits_for_a_reading_in_the_second_slot(self):
        with open(self.path('reading-2.lock'), 'w') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            self.assert_waits_for('a reading holds the reading lock')

    def test_it_waits_while_the_service_answers_requests(self):
        self.answer('journal', '10.0.0.1 - - [24/Dec/2026 19:45:35] "GET /guide/ HTTP/1.1" 200 -\n'); self.assert_waits_for('the service answered 1 requests in the last 300 s')

    def test_an_unreadable_job_list_counts_as_in_use(self):
        os.remove(self.path('jobs-running')); self.assert_waits_for('fleet_jobs could not be read')

    def test_a_job_list_that_is_no_json_counts_as_in_use(self):
        self.answer('jobs-queued', 'no such host'); self.assert_waits_for('fleet_jobs could not be read')

    def test_an_unreadable_lease_list_counts_as_in_use(self):
        os.remove(self.path('leases')); self.assert_waits_for('fleet_leases could not be read')

    def test_an_unreadable_journal_counts_as_in_use(self):
        os.remove(self.path('journal')); self.assert_waits_for('recent_requests could not be read')

    def test_a_job_that_appears_while_the_new_code_is_checked_is_waited_for(self):
        self.answer('jobs-later', '[{"id": "fj-late"}]')      # from the third list on: the first look asks twice
        self.assert_waits_for('fleet job fj-late')

    def test_it_fails_after_a_day_of_waiting_and_still_moves_nothing(self):
        self.answer('jobs-running', '[{"id": "fj-long"}]')
        since = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(hours=25)).isoformat()
        self.answer('state.json', json.dumps({'since': since}))
        code, said = self.call()
        self.assertEqual(code, 1, said)
        self.assertIn(f'waiting since {since}', said)
        self.assert_nothing_moved()


class Moving(Following):
    def test_a_change_to_what_the_server_runs_restarts_it_once_and_the_page_is_served_changed(self):
        self.assertNotIn(b'/*moved*/', self.page())
        target = edit(self.source, *CHANGE_WHAT_IS_SERVED)
        code, said = self.call()
        self.assertEqual(code, 0, said)
        self.assertEqual((self.restarts(), self.head(), self.served()['server']['commit']), (1, target, target))
        self.assertIn(b'/*moved*/', self.page())
        self.assertEqual(self.call(), (0, ''))
        self.assertEqual(self.restarts(), 1)

    def test_a_change_to_the_unit_template_writes_the_unit_and_restarts(self):
        edit(self.source, 'frozen-pages.service.in', 'RestartSec=5', 'RestartSec=6')
        code, said = self.call()
        self.assertEqual((code, self.restarts()), (0, 1), said)
        with open(self.options['unit']) as f: self.assertIn('RestartSec=6', f.read())

    def test_any_other_commit_moves_the_checkout_and_restarts_nothing(self):
        target = edit(self.source, 'frozen_pages.sh', 'set -eu', 'set -eu\n# a note')
        code, said = self.call()
        self.assertEqual((code, self.restarts(), self.head(), self.served()['server']['commit']), (0, 0, target, self.first), said)
        self.assertIn('nothing the server runs changed, so it was not restarted', said)

    def test_code_that_no_longer_fits_a_snapshot_stops_nothing(self):
        address = service.fixtures.PAGE
        target = edit(self.source, 'frozen_pages.py', 'ONE_STATE_PAGES = {', f"ONE_STATE_PAGES = {{\n    {address!r}: {{'removed_inline_scripts': ('no script holds this',)}},")
        code, said = self.call()
        self.assertEqual(code, 1, said)
        self.assertIn('nothing was stopped', said)
        self.assert_nothing_moved()
        self.assertEqual(self.state()['failed'], target)

    def test_a_copy_that_cannot_be_made_is_not_held_against_the_commit(self):
        target = edit(self.source, *CHANGE_WHAT_IS_SERVED)
        real = follow.run
        def no_clone(*command, **options):
            if 'clone' in command: raise follow.Failed('no space left on device')
            return real(*command, **options)
        with mock.patch.object(follow, 'run', no_clone): code, said = self.call()
        self.assertEqual(code, 1, said)
        self.assert_nothing_moved()
        code, said = self.call()
        self.assertEqual((code, self.head()), (0, target), said)

    def test_a_server_that_does_not_come_up_is_put_back_and_its_commit_is_not_tried_again_until_main_moves(self):
        bad = edit(self.source, 'frozen_pages.py', '    first = Home(root, out, base_port, recorded)\n', "    raise SystemExit('broken')\n    first = Home(root, out, base_port, recorded)\n")
        with mock.patch.object(follow, 'START_SECONDS', 5):
            code, said = self.call()
        self.assertEqual(code, 1, said)
        self.assertIn(f'went back to {self.first[:8]}', said)
        self.assertEqual((self.restarts(), self.head(), self.served()['server']['commit']), (2, self.first, self.first))
        self.assertIn(b'<', self.page())
        code, said = self.call()
        self.assertEqual((code, self.restarts()), (1, 2), said)
        self.assertIn(f'{bad[:8]} failed before and is not tried again', said)
        fixed = edit(self.source, 'frozen_pages.py', "    raise SystemExit('broken')\n", '')
        code, said = self.call()
        self.assertEqual((code, self.head()), (0, fixed), said)


class MovingEveryHome(Following):
    """A11-1059: a service that serves a home rounds.txt names beside its own."""
    HOME = os.path.join('.local', 'share', 'a11ign', 'frozen-pages')
    SERVE_OPTIONS = '--rounds "{checkout}/middleware/results/dev-loop/rounds.txt" --retry-seconds 0.2'
    ADDRESS = service.fixtures.PAGE + '?home=exam'
    BREAKS_THE_EXAM = f"ONE_STATE_PAGES = {{\n    {ADDRESS!r}: {{'removed_inline_scripts': ('no script holds this',)}},"

    def add_homes(self):
        self.exam = self.path('.local', 'share', 'a11ign', 'exam')
        archive = self.path('exam.har'); service.fp.write_json(archive, service.fixtures.har())
        service.fp.build(archive, os.path.join(self.exam, 'snapshots', 'page-000'), self.ADDRESS)
        service.fp.write_json(os.path.join(self.exam, 'serve.json'), {'pages': [{'address': self.ADDRESS, 'port': held_ports.block(self, 1)}]})
        rounds = os.path.join(self.source, 'middleware', 'results', 'dev-loop', 'rounds.txt')
        os.makedirs(os.path.dirname(rounds))
        with open(rounds, 'w') as f: f.write('results/exam snapshots=exam\n')
        git(self.source, 'add', '-A'); git(self.source, 'commit', '--quiet', '-m', 'the rounds')

    def setUp(self):
        super().setUp()
        self.wait(lambda: self.exam_server().get('standing'), 'the exam home being served')

    def exam_server(self):
        try:
            with open(os.path.join(self.exam, 'serve.json')) as f: return json.load(f).get('server') or {}
        except (OSError, ValueError): return {}

    def edit_rounds(self, text):
        with open(os.path.join(self.source, 'middleware', 'results', 'dev-loop', 'rounds.txt'), 'w') as f: f.write(text)
        git(self.source, 'commit', '--quiet', '-am', 'the rounds changed')
        return git(self.source, 'rev-parse', 'HEAD')

    def test_a_changed_rounds_file_restarts_the_server(self):
        target = self.edit_rounds('# a note\nresults/exam snapshots=exam\n')
        code, said = self.call()
        self.assertEqual((code, self.restarts(), self.exam_server()['commit']), (0, 1, target), said)
        self.assertIn('middleware/results/dev-loop/rounds.txt', said)

    def test_a_home_the_new_rounds_file_no_longer_names_is_not_waited_for(self):
        target = self.edit_rounds('results/none\n')
        with mock.patch.object(follow, 'START_SECONDS', 10): code, said = self.call()
        self.assertEqual((code, self.restarts(), self.head()), (0, 1, target), said)

    def test_a_commit_from_before_the_homes_were_served_can_still_be_moved_to(self):
        target = edit(self.source, 'frozen-pages.service.in', ' --rounds ../results/dev-loop/rounds.txt', '')
        self.SERVE_OPTIONS = ''      # what the unit of that commit starts
        self.stand_ins()
        with mock.patch.object(follow, 'START_SECONDS', 10): code, said = self.call()
        self.assertEqual((code, self.head()), (0, target), said)

    def test_a_rounds_file_that_cannot_be_read_stops_nothing_and_the_next_commit_is_moved_to(self):
        self.edit_rounds('results/exam snapshots=a/b/c\n')
        code, said = self.call()
        self.assertEqual(code, 1, said)
        self.assertIn('its rounds.txt cannot be read', said)
        self.assert_nothing_moved()
        fixed = self.edit_rounds('# fixed\nresults/exam snapshots=exam\n')
        code, said = self.call()
        self.assertEqual((code, self.head()), (0, fixed), said)

    def test_a_checkout_left_on_a_rounds_file_that_cannot_be_read_is_still_moved_from(self):
        with open(os.path.join(self.checkout, 'middleware', 'results', 'dev-loop', 'rounds.txt'), 'w') as f: f.write('results/exam snapshots=a/b/c\n')
        self.assertEqual(follow.homes(mock.Mock(checkout=self.checkout, env_file=self.options['env_file'])), [self.home])

    def test_the_server_a_reading_started_on_another_home_is_not_taken_for_the_services(self):
        service.fp.write_json(os.path.join(self.home, 'serve.json'), {'server': {'pid': 0}})
        service.fp.write_json(os.path.join(self.exam, 'serve.json'), {'server': {'pid': os.getpid(), 'commit': 'a readings'}})
        self.assertEqual(follow.served_now(mock.Mock(checkout=self.checkout, env_file=self.options['env_file'])), {'server': {'pid': 0}})

    def follower(self): return mock.Mock(checkout=self.checkout, env_file=self.options['env_file'])

    def test_a_home_served_by_another_process_is_not_among_the_servers_homes(self):
        self.assertEqual(follow.homes_up(self.follower()), [self.home, self.exam])
        service.fp.write_json(os.path.join(self.exam, 'serve.json'), {'server': {'pid': os.getpid()}})
        self.assertEqual(follow.homes_up(self.follower()), [self.home])

    def test_a_home_whose_server_is_gone_is_not_served_though_its_address_answers(self):
        ended = subprocess.Popen(['true']); ended.wait()
        for pid, served in ((os.getpid(), True), (ended.pid, False)):
            service.fp.write_json(os.path.join(self.exam, 'serve.json'), {'server': {'pid': pid, 'commit': 'c', 'startedAt': 'now'}, 'pages': [{'url': 'http://127.0.0.1:1/'}]})
            with mock.patch.object(follow, 'answers', lambda url: True): self.assertEqual(follow.serves(self.exam, 'c', 'before'), served, pid)

    def test_code_that_would_lose_another_home_stops_nothing(self):
        edit(self.source, 'frozen_pages.py', 'ONE_STATE_PAGES = {', self.BREAKS_THE_EXAM)
        code, said = self.call()
        self.assertEqual(code, 1, said)
        self.assertIn('nothing was stopped', said)
        self.assert_nothing_moved()

    def test_a_home_that_is_down_already_does_not_hold_the_service_back(self):
        with open(os.path.join(self.exam, 'serve.json')) as f: listed = json.load(f)
        service.fp.write_json(os.path.join(self.exam, 'serve.json'), {'pages': listed['pages']})      # as if it had never started: no server says it serves it
        target = edit(self.source, 'frozen_pages.py', 'ONE_STATE_PAGES = {', self.BREAKS_THE_EXAM)
        with mock.patch.object(follow, 'START_SECONDS', 10): code, said = self.call()
        self.assertEqual((code, self.head()), (0, target), said)

    def edit_the_rule(self, parts, rounds):
        """One commit that changes what a folder of rounds.txt may be, and rounds.txt with it. The module's size changes too: Python takes the running server's bytecode for a source of the same size written in the same second."""
        for name, text in (('middleware/agreement/snapshot_homes.py', None), ('middleware/results/dev-loop/rounds.txt', rounds)):
            path = os.path.join(self.source, name)
            if text is None:
                with open(path) as f: old = f.read()
                self.assertIn('SNAPSHOT_PARTS, KEPT_PARTS = 2, 3', old)
                text = old.replace('SNAPSHOT_PARTS, KEPT_PARTS = 2, 3', f'SNAPSHOT_PARTS, KEPT_PARTS = {parts}, 3  # of another size')
            with open(path, 'w') as f: f.write(text)
        git(self.source, 'commit', '--quiet', '-am', 'the rule and the rounds')
        return git(self.source, 'rev-parse', 'HEAD')

    # A11-1271: the follower under test keeps the rule of two names, and each target has its own
    ONLY_THE_TARGET_READS = (3, 'results/exam snapshots=exam\nresults/deep snapshots=a/b/c\n')

    def test_a_rounds_file_that_only_the_targets_code_reads_is_moved_to(self):
        target = self.edit_the_rule(*self.ONLY_THE_TARGET_READS)
        with mock.patch.object(follow, 'START_SECONDS', 10): code, said = self.call()
        self.assertEqual((code, self.restarts(), self.head()), (0, 1, target), said)
        self.assertEqual((self.served()['server']['commit'], self.exam_server()['commit']), (target, target))

    def test_a_rounds_file_that_the_targets_own_code_refuses_is_not_moved_to(self):
        target = self.edit_the_rule(1, 'results/exam snapshots=exam\nresults/deep snapshots=a/b\n')
        code, said = self.call()
        self.assertEqual(code, 1, said)
        self.assertIn('its rounds.txt cannot be read: ValueError: snapshots=a/b', said)
        self.assert_nothing_moved()
        self.assertEqual(self.state()['failed'], target)

    def test_a_home_lost_at_a_target_only_its_own_code_reads_is_noticed(self):
        edit(self.source, 'frozen_pages.py', 'if self.base_port is None: return', "if self.base_port is None: raise ValueError('broken')\n        if self.base_port is None: return")
        self.edit_the_rule(*self.ONLY_THE_TARGET_READS)
        with mock.patch.object(follow, 'START_SECONDS', 10), mock.patch.object(follow, 'wait_until_serving', wraps=follow.wait_until_serving) as waited: code, said = self.call()
        self.assertEqual(code, 1, said)
        self.assertEqual([call.args[3] for call in waited.call_args_list], [[self.home, self.exam]] * 2)      # the target's homes, then those to go back to
        self.assertIn('from exam within 10 s', said)
        self.assertIn(f'went back to {self.first[:8]}', said)
        self.assertEqual((self.restarts(), self.head(), self.served()['server']['commit'], self.exam_server()['commit']), (2, self.first, self.first, self.first))

    def test_a_target_with_no_homes_module_or_no_rounds_file_names_no_other_home(self):
        copy = self.path('older')
        module, rounds = os.path.join(copy, 'middleware', 'agreement', 'snapshot_homes.py'), follow.rounds_file(copy)
        for path in (module, rounds): os.makedirs(os.path.dirname(path))
        with open(rounds, 'w') as f: f.write('results/exam snapshots=exam\n')
        self.assertEqual(follow.homes_named_by(copy, self.home), ([], None))
        os.remove(rounds)
        with open(module, 'w') as f: f.write('raise SystemExit("not asked")\n')
        self.assertEqual(follow.homes_named_by(copy, self.home), ([], None))

    def test_the_answer_is_read_past_what_the_targets_module_prints_and_its_absence_is_a_refusal(self):
        copy = self.path('chatty')
        module, rounds = os.path.join(copy, 'middleware', 'agreement', 'snapshot_homes.py'), follow.rounds_file(copy)
        for path in (module, rounds): os.makedirs(os.path.dirname(path))
        with open(rounds, 'w') as f: f.write('')
        with open(module, 'w') as f: f.write("print('loaded')\ndef extra_homes(rounds_file, first): return ['other']\n")
        self.assertEqual(follow.homes_named_by(copy, self.home), (['other'], None))
        with open(module, 'w') as f: f.write('raise SystemExit(0)\n')
        homes, unread = follow.homes_named_by(copy, self.home)
        self.assertEqual((homes, bool(unread)), ([], True))
        with open(module, 'w') as f: f.write('raise SystemExit(3)\n')
        homes, unread = follow.homes_named_by(copy, self.home)
        self.assertIn('exited 3', unread)

    def test_a_target_whose_answer_is_not_the_one_asked_for_is_recorded_as_failed(self):
        target = edit(self.source, 'snapshot_homes.py', 'import collections,', "import atexit\natexit.register(print, 'goodbye')      # printed after the answer\nimport collections,")
        code, said = self.call()
        self.assertEqual(code, 1, said)
        self.assertIn('its rounds.txt cannot be read: its code did not answer as asked: goodbye', said)
        self.assert_nothing_moved()
        self.assertEqual(self.state()['failed'], target)

    def test_a_last_line_of_json_that_is_no_pair_is_a_refusal(self):
        copy = self.path('odd')
        module, rounds = os.path.join(copy, 'middleware', 'agreement', 'snapshot_homes.py'), follow.rounds_file(copy)
        for path in (module, rounds): os.makedirs(os.path.dirname(path))
        with open(rounds, 'w') as f: f.write('')
        for line in ('5', '[1, 2, 3]'):
            with open(module, 'w') as f: f.write(f"import os\nprint('{line}', flush=True)\nos._exit(0)\n")
            self.assertEqual(follow.homes_named_by(copy, self.home), ([], f'its code did not answer as asked: {line}'))

    def test_the_targets_module_is_asked_though_the_follower_runs_beside_its_own(self):
        """The follower's unit has the old middleware/agreement as its working directory, which a child Python would import from."""
        target = self.edit_the_rule(*self.ONLY_THE_TARGET_READS)
        with contextlib.chdir(os.path.join(self.checkout, 'middleware', 'agreement')), mock.patch.object(follow, 'START_SECONDS', 10): code, said = self.call()
        self.assertEqual((code, self.head()), (0, target), said)

    def test_a_server_that_does_not_bring_another_home_up_is_put_back(self):
        edit(self.source, 'frozen_pages.py', 'if self.base_port is None: return', "if self.base_port is None: raise ValueError('broken')\n        if self.base_port is None: return")
        with mock.patch.object(follow, 'START_SECONDS', 10): code, said = self.call()
        self.assertEqual(code, 1, said)
        self.assertIn('from exam within 10 s', said)
        self.assertIn(f'went back to {self.first[:8]}', said)
        self.assertEqual((self.restarts(), self.head(), self.exam_server()['commit']), (2, self.first, self.first))


class Installed(service.Hosted):
    """`service-install` and `service-uninstall` write and remove the follower, with the stand-in systemctl."""
    def install(self, **env):
        source = os.path.join(self.root, 'source'); os.makedirs(source); make_source(source)
        stub(self.stub_bin, 'curl', 'exit 0\n')
        self.units = os.path.join(self.root, 'units')
        self.env = {'FROZEN_SERVICE_UNIT': os.path.join(self.units, 'stub.service'), 'FROZEN_SERVICE_CHECKOUT': os.path.join(self.root, 'checkout'), 'FROZEN_SERVICE_SOURCE': source,
                    'HOME': self.root, **env}
        done = self.run_script('service-install', '127.0.0.1', '18400', env=self.env)
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        return done.stdout

    def written(self):
        return sorted(os.path.relpath(os.path.join(folder, name), self.units) for folder, _, names in os.walk(self.units) for name in names)

    def test_the_follower_and_its_drop_in_are_installed_and_removed(self):
        said = self.install(FROZEN_FOLLOW_AFTER='control.service')
        self.assertEqual(self.written(), ['control.service.d/stub.conf', 'stub-follow.service', 'stub.service'])
        with open(os.path.join(self.units, 'stub.service')) as f: unit = f.read()
        self.assertIn(' --rounds ../results/dev-loop/rounds.txt\n', unit)
        self.assertNotRegex(unit.split('[Unit]')[1], '@[A-Z_]+@')      # the follower of before this change renders it, and knows no new name
        self.assertIn('stub-follow.service runs after each control.service', said)
        with open(os.path.join(self.units, 'control.service.d', 'stub.conf')) as f: drop_in = f.read()
        self.assertIn('OnSuccess=stub-follow.service\nOnFailure=stub-follow.service\n', drop_in)
        with open(os.path.join(self.units, 'stub-follow.service')) as f: self.assertIn('\nSuccessExitStatus=SIGTERM\n', f.read(), 'a follower stopped on purpose is no failed unit')
        self.assertEqual(self.run_script('service-uninstall', env=self.env).returncode, 0)
        self.assertEqual(self.written(), [])

    def test_an_install_on_other_ports_is_not_held_back_by_the_recorded_ones(self):
        recorded = os.path.join(self.home, 'serve.json')
        service.fp.write_json(recorded, {'pages': [{'address': 'https://one.example.test/', 'port': 18100}]})
        self.install()
        self.assertFalse(os.path.exists(recorded))
        with open(recorded + '.ports') as f: self.assertEqual(json.load(f)['pages'][0]['port'], 18100)

    def test_where_nothing_would_start_the_follower_the_server_is_installed_and_it_says_so(self):
        said = self.install()      # a service under a test's name follows nothing unless it is told what after
        self.assertEqual(self.written(), ['stub.service'])
        self.assertIn('nothing will update this server', said)


def remove_test_units(name, units, env, run=subprocess.run):
    """Removes what the real-units test put in this user's systemd. The follower is stopped first: left running, it fails once the test's folder goes, and stays loaded as a failed unit. `reset-failed` then clears one that had already failed."""
    service_unit, follower, after = f'{name}.service', f'{name}-follow.service', f'{name}-control.service'
    try:
        run(['systemctl', '--user', 'stop', after, follower], capture_output=True)
        run(['sh', SCRIPT, 'service-uninstall'], env=env, capture_output=True)
    finally:      # the uninstall is not relied on: it may fail without saying so, or never be reached
        for unit in (service_unit, follower): run(['systemctl', '--user', 'disable', '--now', unit], capture_output=True)
        for unit in (service_unit, follower, after):
            with contextlib.suppress(FileNotFoundError): os.remove(os.path.join(units, unit))
        shutil.rmtree(os.path.join(units, f'{after}.d'), ignore_errors=True)
        run(['systemctl', '--user', 'daemon-reload'], capture_output=True)
        for unit in (service_unit, follower, after): run(['systemctl', '--user', 'reset-failed', unit], capture_output=True)      # one a call: a unit that is not loaded fails the whole command


class RemovingTheRealUnits(unittest.TestCase):
    """The real-units test's cleanup, with a recording stand-in for the commands."""
    def removed(self, fails_at=None):
        calls = []
        def run(command, **options):
            calls.append(' '.join(command[2:] if command[0] == 'systemctl' else command[-1:]))
            if calls[-1] == fails_at: raise OSError('planted')
        with tempfile.TemporaryDirectory() as units:
            try: remove_test_units('t', units, {}, run)
            except OSError: pass
        return calls

    DISABLED = ['disable --now t.service', 'disable --now t-follow.service']
    RESET = ['reset-failed t.service', 'reset-failed t-follow.service', 'reset-failed t-control.service']

    def test_the_follower_is_stopped_before_anything_is_removed_and_its_units_are_cleared(self):
        self.assertEqual(self.removed(), ['stop t-control.service t-follow.service', 'service-uninstall', *self.DISABLED, 'daemon-reload', *self.RESET])

    def test_its_units_are_cleared_when_the_uninstall_fails(self):
        self.assertEqual(self.removed(fails_at='service-uninstall')[-3:], self.RESET)

    def test_the_service_is_disabled_when_the_stop_before_the_uninstall_fails(self):
        self.assertEqual(self.removed(fails_at='stop t-control.service t-follow.service')[1:3], self.DISABLED)


@unittest.skipUnless(service.user_systemd(), 'no user systemd here')
class AMergedChangeIsLiveWithoutAHand(unittest.TestCase):
    """The real units, under names, a home, a port, a lock and a source repository of the test's own: never the shared service or control's timer."""
    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup); self.root = d.name
        self.source, self.home, self.bin = (os.path.join(self.root, n) for n in ('source', 'home', 'bin'))
        for folder in (self.source, self.home, self.bin): os.makedirs(folder)
        make_source(self.source); service.make_snapshots(self.home)
        stub(self.bin, 'fleet', 'if [ "$1" = lease ]; then echo \'{"leases": []}\'; else echo "[]"; fi\n')
        name = f'announcement-emulator-frozen-pages-follow-test-{os.getpid()}'
        self.unit, self.after = f'{name}.service', f'{name}-control.service'
        units = os.path.expanduser('~/.config/systemd/user')
        os.makedirs(units, exist_ok=True)      # a host that never had a user unit of its own (CI's runner) has no such folder
        with open(os.path.join(units, self.after), 'w') as f: f.write('[Unit]\nDescription=a stand-in for control\'s unit\n[Service]\nType=oneshot\nExecStart=/bin/true\n')
        self.env = {**os.environ, 'FROZEN_HOME': self.home, 'FROZEN_SERVICE': self.unit, 'FROZEN_SERVICE_UNIT': os.path.join(units, self.unit), 'FROZEN_SERVICE_ENV': os.path.join(self.root, 'service.env'), 'FROZEN_SERVICE_CHECKOUT': os.path.join(self.root, 'checkout'),
                    'FROZEN_SERVICE_SOURCE': self.source, 'FROZEN_FOLLOW_AFTER': self.after, 'FROZEN_READING_LOCK': os.path.join(self.root, 'reading.lock'), 'FROZEN_FOLLOW_STATE': os.path.join(self.root, 'state.json'),
                    'FROZEN_FOLLOW_QUIET': '1', 'FROZEN_FOLLOW_PATH': f'{self.bin}:/usr/local/bin:/usr/bin:/bin'}
        self.addCleanup(remove_test_units, name, units, self.env)      # registered after the folder's own cleanup, so it runs while the folder is still there

    def page(self):
        try:
            with open(os.path.join(self.home, 'serve.json')) as f: url = json.load(f)['pages'][0]['url']
            with urllib.request.urlopen(url, timeout=3) as r: return r.read()
        except (OSError, ValueError, KeyError): return b''

    def test_a_commit_to_main_is_served_after_controls_unit_fires(self):
        installed = subprocess.run(['sh', SCRIPT, 'service-install', '127.0.0.1', '18410'], env=self.env, capture_output=True, text=True, timeout=180)
        self.assertEqual(installed.returncode, 0, installed.stdout + installed.stderr)
        self.assertIn(b'globalThis.Date=F;', self.page())
        self.assertNotIn(b'/*moved*/', self.page())
        target = edit(self.source, *CHANGE_WHAT_IS_SERVED)
        time.sleep(2)      # past the quiet window of the reads above
        subprocess.run(['systemctl', '--user', 'start', self.after], check=True)      # what control's timer does
        # serve.json is watched, not the page: a read of the page is a use, and would hold the follower back
        deadline = time.monotonic() + 60
        while self.served_commit() != target:
            if time.monotonic() > deadline: self.fail(self.what_the_follower_said())
            time.sleep(0.5)
        while b'/*moved*/' not in self.page():
            if time.monotonic() > deadline: self.fail('the restarted server did not answer with the change')
            time.sleep(0.5)

    def what_the_follower_said(self):
        """Its state file, which says what it waits on where the journal cannot be read, and its journal."""
        try:
            with open(self.env['FROZEN_FOLLOW_STATE']) as f: state = f.read()
        except OSError as e: state = f'no state: {e}'
        journal = subprocess.run(['journalctl', '--user', '-u', self.unit.replace('.service', '-follow.service'), '-n', '30', '--no-pager'], capture_output=True, text=True)
        return f'{state}\n{journal.stdout}{journal.stderr}'

    def served_commit(self):
        try:
            with open(os.path.join(self.home, 'serve.json')) as f: return json.load(f)['server']['commit']
        except (OSError, ValueError, KeyError): return None

if __name__ == '__main__': unittest.main()
