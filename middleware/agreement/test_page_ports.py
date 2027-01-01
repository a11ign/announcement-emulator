"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement   (from the repository root)

A11-873: a port of an extra snapshot home that another run holds. Real servers on 127.0.0.1 and free ports the test holds, never the recorded ones."""
import contextlib, fcntl, http.server, io, json, os, signal, socket, subprocess, sys, tempfile, threading, time, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import quiet_monitoring  # noqa: E402,F401
import frozen_pages as fp
import held_ports
import page_ports
import snapshot_homes
import test_frozen_pages as fixtures

BIND = '127.0.0.1'
FOLDER = 'production-exam-9'


class Home(unittest.TestCase):
    """A home of two snapshots under $HOME/.local/share/a11ign, its serve.json on a held block, and the pages file a pass makes."""
    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup); self.root = d.name
        self.home = os.path.join(self.root, '.local', 'share', 'a11ign', FOLDER)
        self.live = [f'{fixtures.PAGE}?page={i}' for i in range(2)]
        for i, address in enumerate(self.live):
            archive = os.path.join(self.root, f'page-{i:03}.har')
            fp.write_json(archive, fixtures.har())
            fp.build(archive, os.path.join(self.home, 'snapshots', f'page-{i:03}'), address)
        self.port = held_ports.block(self, len(self.live))
        self.record(self.port)
        self.pages = self.pages_file()
        self.log = os.path.join(self.root, 'serve.log')
        self.said = io.StringIO()
        self.addCleanup(self.stop_own)

    def record(self, first):
        fp.write_json(os.path.join(self.home, 'serve.json'), {'bind': BIND, 'pages': [{'address': a, 'port': first + i} for i, a in enumerate(self.live)]})

    def pages_file(self, which=(0, 1)):
        path = os.path.join(self.root, 'pages.json')
        urls = {i: f'http://capture-host:{self.port + i}/' for i in which}
        fp.write_json(path, {'sample': [{'url': url, 'address': url, 'live': self.live[i]} for i, url in urls.items()] + [{'url': 'https://live.example/', 'address': 'https://live.example/'}]})
        return path

    def serve(self, first=None, patch='', snapshots=None):
        """A server of another run: a process of its own, over the same snapshots. `patch` is what its frozen_pages.py does differently."""
        first = first or self.port
        code = (f'import sys; sys.path.insert(0, {HERE!r}); import frozen_pages as fp\n{patch}\n'
                f'fp.serve({snapshots or os.path.join(self.home, "snapshots")!r}, {BIND!r}, {first}, {os.path.join(self.root, f"other-{first}.json")!r})')
        process = subprocess.Popen([sys.executable, '-c', code], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
        self.addCleanup(self.end, process)
        self.assertTrue(process.stdout.readline().startswith('ready '))
        return process

    def end(self, process):
        process.kill(); process.wait(); process.stdout.close()

    def stop_own(self):
        subprocess.run(['sh', page_ports.SCRIPT, 'serve-stop', '--own'], env={**os.environ, 'FROZEN_HOME': self.home}, capture_output=True)

    def serve_home(self, wait=1, **options):
        with contextlib.redirect_stderr(self.said):
            return page_ports.serve_home(self.home, self.pages, BIND, self.log, wait=wait, look=0.1, **{'seconds': 2, **options})


class Decision(Home):
    def test_a_free_block_gets_a_server_of_the_passs_own(self):
        self.assertEqual(self.serve_home(), ('own', {}))
        self.assertTrue(page_ports.is_held(BIND, self.port + 1))

    def test_a_server_of_the_same_snapshots_is_borrowed(self):
        other = self.serve()
        state, identities = self.serve_home()
        self.assertEqual((state, sorted(identities), {pid for pid, _ in identities.values()}), ('borrowed', [str(self.port), str(self.port + 1)], {other.pid}))
        self.assertIn(f'held by PID {other.pid} (', self.said.getvalue())

    def test_a_server_whose_code_answers_differently_is_not_borrowed_and_the_path_is_named(self):
        self.serve(patch="fp.CONSENT_MANAGEMENT['script_names'] += ('site.css',)")
        with self.assertRaisesRegex(page_ports.Refused, rf'ran out.*port {self.port} answers GET /__o/cdn\.example\.test/site\.css differently from this working tree'):
            self.serve_home()

    def test_a_server_that_does_not_answer_a_mirrored_frames_root_path_as_this_tree_does_is_not_borrowed(self):
        self.serve()      # its code has the page's switch off; this tree's, on (A11-963)
        with mock.patch.dict(fp.ONE_STATE_PAGES, {self.live[0]: {'mirrored_root_paths': True}}):
            with self.assertRaisesRegex(page_ports.Refused, rf'ran out.*port {self.port} answers GET /site\.css differently from this working tree'):
                self.serve_home()

    def test_a_server_that_answers_a_mirrored_frames_root_path_where_this_tree_does_not_is_not_borrowed(self):
        self.serve(patch=f"fp.ONE_STATE_PAGES[{self.live[0]!r}] = {{'mirrored_root_paths': True}}")
        with self.assertRaisesRegex(page_ports.Refused, rf'ran out.*port {self.port} answers GET /site\.css differently from this working tree'):
            self.serve_home()

    def test_a_server_that_differs_is_compared_once(self):
        self.serve(patch="fp.CONTENT_SECURITY_POLICY = 'default-src *'")      # the headers a page runs under count as what it is served
        compared, real = [], page_ports.first_difference
        page_ports.first_difference = lambda *a: compared.append(1) or real(*a)
        self.addCleanup(setattr, page_ports, 'first_difference', real)
        with self.assertRaisesRegex(page_ports.Refused, 'differently'): self.serve_home(wait=1)
        self.assertEqual(len(compared), 1)

    def test_only_a_later_port_held_is_found_and_waited_for(self):
        with socket.create_server((BIND, self.port + 1)):
            with self.assertRaisesRegex(page_ports.Refused, rf'port {self.port + 1} is held by PID {os.getpid()} .*port {self.port}, which the pass reads, is free'):
                self.serve_home()

    def test_a_listener_that_does_not_answer_yet_is_waited_for_and_borrowed_once_it_serves(self):
        silent = [socket.create_server((BIND, self.port + i)) for i in range(2)]
        def start():
            time.sleep(1)
            for listener in silent: listener.close()
            self.serve()
        later = threading.Thread(target=start); later.start()
        try: state, _ = self.serve_home(wait=30, seconds=0.3)
        finally: later.join()
        self.assertEqual(state, 'borrowed')
        self.assertIn('no answer yet', self.said.getvalue())

    def test_held_ports_that_hold_no_page_of_the_pass_are_not_waited_for(self):
        self.pages = self.pages_file(which=())
        with socket.create_server((BIND, self.port)):
            self.assertEqual(self.serve_home(wait=60), ('unneeded', {}))

    def test_the_holder_is_found_where_the_bind_address_is_a_name(self):
        with socket.create_server(('127.0.0.1', self.port)):
            self.assertEqual(page_ports.listener_pid('localhost', self.port), os.getpid())

    def test_a_listener_on_another_address_is_no_conflict(self):
        with socket.create_server(('127.0.0.2', self.port)):
            self.assertFalse(page_ports.is_held(BIND, self.port))

    def test_a_serve_json_that_no_longer_names_the_recorded_ports_is_refused(self):
        rounds = os.path.join(self.root, 'rounds.txt')
        with open(rounds, 'w') as f: f.write(f'results/exam snapshots={FOLDER}\n')
        self.addCleanup(setattr, page_ports, 'ROUNDS', page_ports.ROUNDS); page_ports.ROUNDS = rounds
        listed = fp.load(self.pages)
        fp.write_json(self.pages, {'sample': [{**page, 'round': 'exam'} for page in listed['sample']]})
        for first in (self.port + 500, self.port + 1, self.port - 1):
            self.record(first)
            with self.assertRaisesRegex(page_ports.Refused, 'its recorded ports were changed', msg=first):
                self.serve_home()

    def test_a_page_of_another_round_with_the_same_live_address_is_not_this_homes(self):
        fp.write_json(self.pages, {'sample': [{'address': 'http://capture-host:18100/', 'live': self.live[0], 'round': 'another'}]})
        self.assertEqual(page_ports.needed_pages(self.home, self.pages, [self.port, self.port + 1]), {})

    def test_the_passs_own_server_that_fails_with_no_port_held_ends_the_pass(self):
        fp.write_json(os.path.join(self.home, 'snapshots', 'page-001', 'index.json'), {'address': self.live[1]})
        with self.assertRaisesRegex(page_ports.Refused, 'did not start'): self.serve_home()

    def test_the_address_is_printed_as_capture_host(self):
        with contextlib.redirect_stderr(self.said): page_ports.say(BIND, f'on {BIND}:1')
        self.assertEqual(self.said.getvalue(), 'dev_loop.sh: on capture-host:1\n')


class RecordedRequests(fixtures.Base):
    def test_a_page_served_as_another_origins_document_is_compared_on_that_origins_root_relative_files(self):
        recording = {'log': {'entries': [fixtures.entry('https://short.example.test/', body='<html></html>'), fixtures.entry('https://portal.example.test/', body='<html></html>'),
                                         fixtures.entry('https://portal.example.test/assets/site.css', mime='text/css', body='h1 {}')]}}
        fp.build(self.write('page-000.har', recording), self.path('page-000'), 'https://short.example.test/')
        with mock.patch.dict(fp.ONE_STATE_PAGES, {'https://short.example.test/': {'document_origin': 'https://portal.example.test'}}):
            requests = fp.recorded_requests(self.path('page-000'))
        self.assertEqual(sorted(requests), [('GET', '/'), ('GET', '/__o/portal.example.test/'), ('GET', '/__o/portal.example.test/assets/site.css'), ('GET', '/assets/site.css')])


class OneStartAtATime(Home):
    def test_a_reading_looks_at_the_ports_only_once_no_other_is_starting_a_server(self):
        holding = open(os.path.join(self.home, page_ports.STARTING), 'a'); self.addCleanup(holding.close)
        fcntl.flock(holding, fcntl.LOCK_EX)
        answered = []
        other = threading.Thread(target=lambda: answered.append(self.serve_home()), daemon=True); other.start()
        other.join(1.5)
        self.assertEqual((answered, page_ports.is_held(BIND, self.port)), ([], False))
        fcntl.flock(holding, fcntl.LOCK_UN); other.join(60)
        self.assertEqual(answered, [('own', {})])


class KeptWhileRead(Home):
    """A11-947: a server a reading started stays while any reading holds the home's readers lock, and ends itself after."""
    def reader(self):
        code = f'import fcntl, time\nf = open({os.path.join(self.home, "readers.lock")!r}, "a"); fcntl.flock(f, fcntl.LOCK_SH); print("held", flush=True); time.sleep(300)'
        process = subprocess.Popen([sys.executable, '-c', code], stdout=subprocess.PIPE, text=True)
        self.addCleanup(self.end, process)
        self.assertEqual(process.stdout.readline(), 'held\n')
        return process

    def test_the_server_stays_while_a_second_reading_holds_it_and_is_gone_soon_after_the_last_is_killed(self):
        first, second = self.reader(), self.reader()
        self.assertEqual(self.serve_home(), ('own', {}))
        self.end(first); time.sleep(2.5)
        self.assertTrue(page_ports.is_held(BIND, self.port), 'the server of a reading that another still reads was stopped')
        second.send_signal(signal.SIGKILL); second.wait()
        end = time.monotonic() + 15
        while page_ports.is_held(BIND, self.port):
            self.assertLess(time.monotonic(), end, 'the server outlived every reading')
            time.sleep(0.1)

    def test_a_server_that_a_reading_started_and_that_differs_is_not_waited_for(self):
        other = self.serve(patch="fp.CONTENT_SECURITY_POLICY = 'default-src *'")
        for name in ('serve.pid', page_ports.KEPT):
            with open(os.path.join(self.home, name), 'w') as f: f.write(str(other.pid))
        began = time.monotonic()
        with self.assertRaisesRegex(page_ports.Differs, 'differently'): self.serve_home(wait=60)
        self.assertLess(time.monotonic() - began, 30)


class AfterAReading(Home):
    def setUp(self):
        super().setUp()
        self.other = self.serve()
        self.borrowed = os.path.join(self.root, 'borrowed.jsonl')
        printed = io.StringIO()
        with contextlib.redirect_stderr(self.said), contextlib.redirect_stdout(printed):
            self.assertEqual(page_ports.main(['serve', self.home, self.pages, BIND, self.borrowed, self.log]), 0)
        self.assertEqual(printed.getvalue(), 'borrowed\n')

    def check(self):
        with contextlib.redirect_stderr(self.said): return page_ports.main(['check', BIND, self.borrowed])

    def test_the_same_server_passes(self):
        self.assertEqual(self.check(), 0)

    def test_a_server_that_is_gone_fails_it(self):
        self.end(self.other)
        self.assertEqual(self.check(), 1)
        self.assertIn(f'borrowed from PID {self.other.pid} is gone or replaced: port {self.port} is free', self.said.getvalue())

    def test_a_server_that_was_replaced_fails_it(self):
        self.end(self.other); replacement = self.serve()
        self.assertEqual(self.check(), 1)
        self.assertIn(f'held by PID {replacement.pid}', self.said.getvalue())


class ShellSteps(Home):
    def function(self, name): return subprocess.run(['sed', '-n', f'/^{name}()/,/^}}/p', os.path.join(HERE, 'dev_loop.sh')], capture_output=True, text=True, check=True).stdout

    def shell(self, code, **env):
        return subprocess.run(['sh', '-c', code], capture_output=True, text=True, timeout=90,
                              env={**os.environ, 'HOME': self.root, 'ROOT': self.root, 'HERE': HERE, 'BIND': BIND, 'EXTRA_HOMES': FOLDER, **env})


class AReadingOfABorrowedServer(ShellSteps):
    """dev_loop.sh's read_pages, borrowing through its serve_extra_homes; the browsers' part is stubbed."""
    BUILD = '1.2.3'

    def read(self, during_the_reading, measure=':'):
        project = os.path.join(self.root, 'loop', 'projects', self.BUILD); os.makedirs(project)
        os.makedirs(os.path.join(self.root, 'out'))
        reading = os.path.join(project, 'test-results', 'announcement-emulator')
        run = json.dumps({'workers': [{'startup': {'chromium': self.BUILD}}]})
        code = ('set -eu\nOUT="$ROOT/out"; HOME_DIR="$ROOT/loop"; PAGES="$ROOT/pages.json"; READINGS="$ROOT/readings"; OWN_HOMES=""; BORROWED=""\n'
                f'BUILDS="{self.BUILD}=0"; LINUX=devtools-linux; ONLY=""; RECORD=""; SHARDS_ASKED=2; COPY_LIMIT_LOG=""\n'
                'serve_frozen() { SERVED_PAGES="$PAGES"; serve_extra_homes; }; plan_sweeps() { :; }; stamp() { :; }\n'
                'queue_build() { open_build || return 1; loops=1; }; read_queued_pages() { :; }\n'      # the queue of the pages and its copies are stubbed
                f'measure_walk_starts() {{ {measure}; }}\n'      # A11-1173: its browser is stubbed too
                'choose_shards() { SHARDS=2; SHARDS_FROM=stub; SHORT_LEASE=""; }\n'
                f"read_corpus() {{ build_widest=1; mkdir -p '{reading}'; echo '{run}' > '{reading}/run.json'; echo '{{}}' > '{reading}/../report.json'; {during_the_reading}; }}\n"
                + self.function('hold_homes') + self.function('holding') + self.function('serve_extra_homes') + self.function('served_identity') + self.function('ran_in_build') + self.function('keep_repeated') + self.function('keep_build') + ''.join(map(self.function, ('use_build', 'use_queue', 'open_build', 'finish_build', 'read_queue'))) + self.function('read_pages') + 'status=0; read_pages || status=$?; echo "status:$status"\n')
        result = self.shell(code)
        kept = os.path.exists(os.path.join(self.root, 'readings', self.BUILD, 'report.json'))
        return result, kept

    def test_a_reading_during_which_what_served_the_pages_changed_is_not_kept(self):
        """A11-941: the server says it is other code at the end of the reading than at its start."""
        self.serve()
        restarted = '{"server": {"pid": %s, "commit": "later"}, "pages": [{"port": 1, "path": "/", "served": "other"}]}'
        result, kept = self.read(f"printf '{restarted}' $$ > '{os.path.join(self.home, 'serve.json')}'")
        self.assertEqual((result.stdout, kept), ('status:1\n', False), result.stderr)
        self.assertIn('what served the saved pages changed during the reading', result.stderr)

    def test_a_reading_during_which_the_server_stayed_is_kept(self):
        self.serve()
        result, kept = self.read(':')
        self.assertEqual((result.stdout, kept), ('status:0\n', True), result.stderr)
        self.assertIn('is borrowed', result.stderr)

    def test_a_build_whose_walk_starts_were_not_measured_is_not_read(self):
        """A11-1173."""
        self.serve()
        result, kept = self.read('echo was-read', measure='false')
        self.assertEqual((result.stdout, kept), ('status:1\n', False), result.stderr)
        self.assertIn(f'the walk starts in {self.BUILD} were not measured: not read', result.stderr)

    def test_a_reading_during_which_the_server_was_stopped_is_not_kept(self):
        other = self.serve()
        result, kept = self.read(f'kill {other.pid}; sleep 1')
        self.assertEqual((result.stdout, kept), ('status:1\n', False), result.stderr)
        self.assertIn(f'borrowed from PID {other.pid} is gone or replaced', result.stderr)
        self.assertIn(f'the reading in {self.BUILD} may have read another server\'s pages, or none: not kept', result.stderr)


class TheShellsOwnSteps(ShellSteps):
    """dev_loop.sh's serve_extra_homes, with the real frozen_pages.sh."""
    def run_shell(self, **env):
        os.makedirs(os.path.join(self.root, 'out'), exist_ok=True)
        return self.shell('set -eu\nOUT="$ROOT/out"; HOME_DIR="$ROOT/loop"; PAGES="$ROOT/pages.json"; SERVED_PAGES="$ROOT/served.json"; STARTED_SERVER=0\n'
                          + self.function('give_way') + self.function('hold_homes') + self.function('serve_extra_homes') + 'serve_extra_homes\necho served\n', **env)

    def test_a_port_held_by_a_server_of_the_same_snapshots_is_shared_and_left_running(self):
        other = self.serve()
        result = self.run_shell()
        self.assertEqual((result.returncode, result.stdout), (0, 'served\n'), result.stderr)
        self.assertIn(f'{FOLDER} is borrowed, and left running', result.stderr)
        self.assertIn(f'held by PID {other.pid} (', result.stderr)
        self.assertIsNone(other.poll(), "the pass stopped another run's server")
        self.assertTrue(page_ports.is_held(BIND, self.port))
        self.assertTrue(os.path.getsize(os.path.join(self.root, 'out', 'borrowed-servers.jsonl')))

    def stranger(self):
        process = subprocess.Popen([sys.executable, '-m', 'http.server', str(self.port), '--bind', BIND], cwd=self.root, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.addCleanup(lambda: (process.kill(), process.wait()))
        for _ in range(100):
            if page_ports.is_held(BIND, self.port): break
            time.sleep(0.1)
        return process

    def test_a_port_held_by_something_else_ends_the_pass_and_names_the_holder(self):
        other = self.stranger()
        fp.write_json(os.path.join(self.home, 'serve.json'), {'bind': BIND, 'pages': [{'address': a, 'port': self.port + i} for i, a in enumerate(self.live)]})
        self.pages = self.pages_file(which=(0,))
        result = self.run_shell(DEV_LOOP_PORT_WAIT='1')
        self.assertEqual((result.returncode, result.stdout), (1, ''), result.stderr)
        self.assertIn(f'the wait of 1 s ran out: {FOLDER}: port {self.port} is held by PID {other.pid} (', result.stderr)
        self.assertIn('-m http.server', result.stderr)
        self.assertIsNone(other.poll())

    def test_a_port_freed_during_the_wait_gets_a_server_of_the_passs_own(self):
        other = self.stranger()
        threading.Timer(2, other.kill).start()
        result = self.run_shell(DEV_LOOP_PORT_WAIT='60')
        self.assertEqual((result.returncode, result.stdout), (0, 'served\n'), result.stderr)
        self.assertIn('waiting up to', result.stderr)
        self.assert_the_port_is_let_go()

    def assert_the_port_is_let_go(self, seconds=15):
        end = time.monotonic() + seconds
        while page_ports.is_held(BIND, self.port):
            self.assertLess(time.monotonic(), end, "the reading's server outlived every reading")
            time.sleep(0.1)


class StandingServer(ShellSteps):
    """A11-1059: the standing server, the real one over a home of its own and the homes a rounds file names."""
    OTHER = 'production-exam-8'

    def setUp(self):
        super().setUp()
        shared = os.path.dirname(self.home)
        self.first, self.other = os.path.join(shared, 'frozen-pages'), os.path.join(shared, self.OTHER)
        for home, name in ((self.first, 'first'), (self.other, 'other')):
            archive = os.path.join(self.root, f'{name}.har'); fp.write_json(archive, fixtures.har())
            fp.build(archive, os.path.join(home, 'snapshots', 'page-000'), f'{fixtures.PAGE}?home={name}')
        self.other_port = held_ports.block(self, 1)
        fp.write_json(os.path.join(self.other, 'serve.json'), {'bind': BIND, 'pages': [{'address': f'{fixtures.PAGE}?home=other', 'port': self.other_port}]})

    def standing(self, patch=''):
        rounds = os.path.join(self.root, 'rounds.txt')
        with open(rounds, 'w') as f: f.write(f'results/a snapshots={FOLDER}\nresults/b snapshots={self.OTHER}\n')
        code = (f'import sys; sys.path.insert(0, {HERE!r}); import frozen_pages as fp\n{patch}\n'
                f'fp.serve({os.path.join(self.first, "snapshots")!r}, {BIND!r}, 0, {os.path.join(self.first, "serve.json")!r}, {rounds!r})')
        process = subprocess.Popen([sys.executable, '-c', code], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, env={**os.environ, 'HOME': self.root})
        self.addCleanup(self.end, process)
        self.assertTrue(process.stdout.readline().startswith('ready 4 pages'))
        return process

    def test_a_reading_that_finds_every_home_up_starts_no_server(self):
        server = self.standing()
        listeners = lambda: [page_ports.listener_pid(BIND, port) for port in (self.port, self.port + 1, self.other_port)]
        self.assertEqual(listeners(), [server.pid] * 3)
        os.makedirs(os.path.join(self.root, 'out'))
        result = self.shell('set -eu\nOUT="$ROOT/out"; HOME_DIR="$ROOT/loop"; PAGES="$ROOT/pages.json"\n' + self.function('give_way') + self.function('hold_homes') + self.function('serve_extra_homes') + 'serve_extra_homes\necho served\n',
                            EXTRA_HOMES=f'{FOLDER} {self.OTHER}')
        self.assertEqual((result.returncode, result.stdout), (0, 'served\n'), result.stderr)
        self.assertIn(f'{FOLDER} is borrowed, and left running', result.stderr)
        self.assertEqual([name for home in (self.home, self.other) for name in ('serve.pid', page_ports.KEPT, 'serve.log') if os.path.exists(os.path.join(home, name))], [])
        self.assertEqual(listeners(), [server.pid] * 3)

    def test_the_standing_server_is_borrowed_though_it_answers_differently_and_the_path_is_named(self):
        server = self.standing(patch="fp.CONTENT_SECURITY_POLICY = 'default-src *'")
        began = time.monotonic()
        state, identities = self.serve_home(wait=60)
        self.assertEqual((state, {pid for pid, _ in identities.values()}), ('borrowed', {server.pid}))
        self.assertLess(time.monotonic() - began, 30)
        self.assertRegex(self.said.getvalue(), rf'it is the standing server, though port {self.port} answers GET /\S* differently from this working tree')

    def test_a_server_is_not_taken_for_the_standing_one_by_a_serve_json_of_another_process(self):
        self.serve(patch="fp.CONTENT_SECURITY_POLICY = 'default-src *'")
        fp.write_json(os.path.join(self.home, 'serve.json'), {'bind': BIND, 'server': {'standing': True, 'pid': os.getpid()},
                                                              'pages': [{'address': a, 'port': self.port + i} for i, a in enumerate(self.live)]})
        with self.assertRaisesRegex(page_ports.Refused, 'differently'): self.serve_home()



class ARemovedPage(unittest.TestCase):
    """A11-1238: a home of five recorded pages of which the 2nd and 4th snapshots were removed."""
    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup); self.root = d.name
        self.home = os.path.join(self.root, '.local', 'share', 'a11ign', 'wide', 'a')
        self.live = [f'{fixtures.PAGE}?page={i}' for i in range(5)]
        for i, address in enumerate(self.live):
            if i in (1, 3): continue
            archive = os.path.join(self.root, f'page-{i:03}.har')
            fp.write_json(archive, fixtures.har())
            fp.build(archive, os.path.join(self.home, 'snapshots', f'page-{i:03}'), address)
        self.port = held_ports.block(self, len(self.live))
        self.entries = [{'address': a, 'port': self.port + i, 'path': '/', 'served': 'before'} for i, a in enumerate(self.live)]
        fp.write_json(os.path.join(self.home, 'serve.json'), {'bind': BIND, 'pages': self.entries})
        self.said = io.StringIO()

    def pages_file(self, *which):
        path = os.path.join(self.root, 'pages.json')
        fp.write_json(path, {'sample': [{'url': f'http://capture-host:{self.port + i}/', 'address': f'http://capture-host:{self.port + i}/', 'live': self.live[i]} for i in which]})
        return path

    def test_the_others_are_served_on_their_recorded_ports_and_no_port_is_lost(self):
        self.addCleanup(subprocess.run, ['sh', page_ports.SCRIPT, 'serve-stop', '--own'], env={**os.environ, 'FROZEN_HOME': self.home}, capture_output=True)
        with contextlib.redirect_stderr(self.said):
            state, _ = page_ports.serve_home(self.home, self.pages_file(0, 2, 4), BIND, os.path.join(self.root, 'log'), wait=30, look=0.2)
        self.assertEqual(state, 'own')
        self.assertEqual([page_ports.is_held(BIND, self.port + i) for i in range(5)], [True, False, True, False, True])
        kept = fp.load(os.path.join(self.home, 'serve.json'))['pages']
        self.assertEqual([(page['address'], page['port']) for page in kept], [(page['address'], page['port']) for page in self.entries])
        self.assertEqual([page['served'] == 'before' for page in kept], [False, True, False, True, False])

    def test_the_ports_of_the_removed_pages_are_not_ones_a_server_holds(self):
        self.assertEqual(page_ports.served_ports(self.home), [self.port, self.port + 2, self.port + 4])

    def test_a_passs_own_server_is_asked_for_the_recorded_ports(self):
        with mock.patch.object(page_ports, 'run_frozen_pages', return_value=1) as run: page_ports.keep(self.home, BIND, str(self.port))
        self.assertEqual(run.call_args.args, (self.home, 'serve-start', '--own', '--recorded', BIND, str(self.port)))

    def test_writing_serve_json_again_keeps_the_pages_that_are_not_served(self):
        home = fp.Home(os.path.join(self.home, 'snapshots'), os.path.join(self.home, 'serve.json'), recorded=True)
        home.found, home.unserved = fp.recorded_servers(self.home, home.root, BIND)
        for server, _ in home.found: self.addCleanup(server.server_close)
        fp.publish(home, BIND, {})
        kept = fp.load(home.out)['pages']
        self.assertEqual([(page['address'], page['port']) for page in kept], [(page['address'], page['port']) for page in self.entries])

    def test_a_pass_finds_each_page_by_its_recorded_port(self):
        needed = page_ports.needed_pages(self.home, self.pages_file(2, 4), [self.port + i for i in range(5)])
        self.assertEqual({port: os.path.basename(folder) for port, folder in needed.items()}, {self.port + 2: 'page-002', self.port + 4: 'page-004'})

    def test_a_page_whose_snapshot_is_gone_is_refused(self):
        with self.assertRaisesRegex(page_ports.Refused, 'has no snapshot'): page_ports.needed_pages(self.home, self.pages_file(1), [self.port + i for i in range(5)])

    def test_a_snapshot_that_is_not_recorded_is_refused(self):
        fp.write_json(os.path.join(self.home, 'serve.json'), {'bind': BIND, 'pages': self.entries[1:]})
        with self.assertRaisesRegex(ValueError, 'records no port for the snapshot page-000'): fp.recorded_servers(self.home, os.path.join(self.home, 'snapshots'), BIND)

    def test_the_standing_server_still_refuses_the_home(self):
        with self.assertRaisesRegex(ValueError, 'records other pages or ports'): fp.recorded_base_port(self.home, os.path.join(self.home, 'snapshots'))


class HeldHomes(ShellSteps):
    """A11-1238: one process holds the readers lock of every home of a pass, however many."""
    def test_five_homes_are_held_until_the_pass_ends(self):
        names = [f'wide/{n}' for n in range(5)]
        for name in names: os.makedirs(os.path.join(self.root, '.local', 'share', 'a11ign', name))
        look = ('python3 -c \'import fcntl, sys\nfor path in sys.argv[1:]:\n    try: fcntl.flock(open(path, "a"), fcntl.LOCK_EX | fcntl.LOCK_NB); print("free")\n    except BlockingIOError: print("held")\' '
                + ' '.join(f'"$HOME/.local/share/a11ign/{name}/readers.lock"' for name in names))
        result = self.shell('set -eu\nOUT="$ROOT"\n' + self.function('hold_homes') + self.function('holding') + f'hold_homes\nholding && echo holding\n{look}\nkill "$HOLDER"; wait "$HOLDER" || true\nholding || echo gone\n',
                            EXTRA_HOMES=' '.join(names))
        self.assertEqual(result.stdout.split(), ['holding', *['held'] * 5, 'gone'], result.stderr)

if __name__ == '__main__': unittest.main()
