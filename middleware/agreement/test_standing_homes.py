"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement   (from the repository root)

A11-1059: the standing page server serves every home rounds.txt names. The real program over generated pages, a HOME of the test's own, on 127.0.0.1 and ports the test holds: never the real homes or the recorded ports."""
import fcntl, json, os, re, socket, subprocess, sys, tempfile, time, unittest, urllib.request
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import quiet_monitoring  # noqa: E402,F401
import dev_loop
import frozen_pages as fp
import held_ports
import page_ports
import served_by
import snapshot_homes
import test_frozen_pages as fixtures

BIND = '127.0.0.1'
COMMITTED_ROUNDS = os.path.join(HERE, '..', 'results', 'dev-loop', 'rounds.txt')


class Homes(unittest.TestCase):
    """A HOME with the standing server's own home and two homes rounds.txt names, each with its recorded serve.json."""
    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup); self.root = d.name
        self.shared = os.path.join(self.root, '.local', 'share', 'a11ign')
        self.first = self.make_home('frozen-pages')
        self.four, self.five = self.make_home('exam-4'), self.make_home('exam-5')
        self.record(self.four); self.record(self.five)
        self.rounds = os.path.join(self.root, 'rounds.txt')
        self.name_rounds('exam-4', 'exam-5')
        self.log = os.path.join(self.root, 'server.log')

    def make_home(self, name, count=2):
        home = os.path.join(self.shared, name)
        for i in range(count):
            archive = os.path.join(self.root, f'{name}-{i}.har')
            fp.write_json(archive, fixtures.har())
            fp.build(archive, os.path.join(home, 'snapshots', f'page-{i:03}'), f'{fixtures.PAGE}?{name}={i}')
        return home

    def record(self, home, first=None):
        addresses = [fp.load(os.path.join(d, 'index.json'))['address'] for d in fp.snapshot_dirs(os.path.join(home, 'snapshots'))]
        first = first or held_ports.block(self, len(addresses))
        fp.write_json(os.path.join(home, 'serve.json'), {'bind': BIND, 'pages': [{'address': a, 'port': first + i} for i, a in enumerate(addresses)]})

    def name_rounds(self, *folders):
        with open(self.rounds, 'w', encoding='utf-8') as f: f.write('# a comment snapshots=no\nresults/first\n' + ''.join(f'results/{n} snapshots={n}\n' for n in folders))

    def recorded(self, home): return [page['port'] for page in fp.load(os.path.join(home, 'serve.json'))['pages']]

    def command(self, base_port=0, rounds=True):
        words = [sys.executable, os.path.join(HERE, 'frozen_pages.py'), 'serve', os.path.join(self.first, 'snapshots'), '--bind', BIND, '--base-port', str(base_port), '--out', os.path.join(self.first, 'serve.json')]
        return words + (['--rounds', self.rounds, '--retry-seconds', '0.2'] if rounds else [])

    def serve(self, refused=(), **options):
        """The program, once it says it is ready and that it serves every home but those of `refused`."""
        with open(self.log, 'w') as log: process = subprocess.Popen(self.command(**options), stdout=subprocess.PIPE, stderr=log, text=True, env={**os.environ, 'HOME': self.root})
        self.addCleanup(self.end, process)
        self.ready = process.stdout.readline()
        self.assertTrue(self.ready.startswith('ready '), self.said())
        # each refused home is named before `ready`, so a home lost by accident fails here, in the server's own words
        self.assertEqual(sorted(re.findall(r'^not serving (.+?): ', self.said(), re.MULTILINE)), sorted(refused), self.said())
        return process

    def end(self, process):
        process.kill(); process.wait(); process.stdout.close()

    def said(self):
        with open(self.log, encoding='utf-8') as f: return f.read()

    def status(self, port):
        with urllib.request.urlopen(f'http://{BIND}:{port}{fp.path_of(fixtures.PAGE.replace("guide?", "guide/?"))}', timeout=5) as response: return response.status

    def wait(self, condition, what, seconds=20):
        end = time.monotonic() + seconds
        while not condition():
            self.assertLess(time.monotonic(), end, f'{what} did not happen: {self.said()}')
            time.sleep(0.1)

    def standing(self, home): return (fp.load(os.path.join(home, 'serve.json')).get('server') or {}).get('standing') is True


class EveryHome(Homes):
    def test_a_page_of_each_home_is_read_and_a_broken_home_is_named(self):
        broken = self.make_home('broken'); self.record(broken)
        with open(os.path.join(broken, 'snapshots', 'page-001', 'index.json'), 'w') as f: f.write('{')
        self.name_rounds('exam-4', 'broken', 'exam-5')
        recorded = {home: self.recorded(home) for home in (self.four, self.five)}
        self.serve(refused=('broken',))
        first = fp.load(os.path.join(self.first, 'serve.json'))['pages']
        self.assertEqual([self.status(port) for port in (first[0]['port'], recorded[self.four][1], recorded[self.five][0])], [200, 200, 200])
        self.assertIn('not serving broken: ', self.said())
        self.assertEqual({home: self.recorded(home) for home in recorded}, recorded)
        self.assertTrue(self.ready.startswith('ready 6 pages, '), self.ready)

    def test_each_served_home_gets_its_serve_json_and_served_log(self):
        self.serve()
        for home in (self.first, self.four, self.five):
            data = fp.load(os.path.join(home, 'serve.json'))
            self.assertEqual((data['bind'], data['server']['standing'], len(data['pages']), sorted(data['pages'][0])), (BIND, True, 2, ['address', 'path', 'port', 'served', 'url']))
            self.assertEqual([event['event'] for event in served_by.read_log(os.path.join(home, served_by.LOG))], ['start'])

    def test_a_stopped_server_lets_go_of_every_port_and_logs_the_stop_of_each_home(self):
        process = self.serve()
        held = self.recorded(self.five)
        process.terminate(); self.assertEqual(process.wait(timeout=10), 0, self.said())
        self.assertFalse(any(page_ports.is_held(BIND, port) for port in held))
        for home in (self.first, self.four, self.five): self.assertEqual([e['event'] for e in served_by.read_log(os.path.join(home, served_by.LOG))], ['start', 'stop'])

    def test_a_missing_home_one_without_serve_json_and_one_recorded_otherwise_are_refused_by_name(self):
        unrecorded = self.make_home('unrecorded')
        with open(os.path.join(self.five, 'serve.json')) as f: listed = json.load(f)
        listed['pages'][1]['port'] += 7
        fp.write_json(os.path.join(self.five, 'serve.json'), listed)
        with open(os.path.join(self.five, 'serve.json')) as f: before = f.read()
        self.name_rounds('gone', 'unrecorded', 'exam-5', 'exam-4')
        self.serve(refused=('gone', 'unrecorded', 'exam-5'))
        self.assertIn(f'not serving gone: no folder {self.shared}/gone/snapshots', self.said())
        self.assertIn(f'not serving unrecorded: no {unrecorded}/serve.json', self.said())
        self.assertIn(f'not serving exam-5: {self.five}/serve.json records other pages or ports', self.said())
        with open(os.path.join(self.five, 'serve.json')) as f: self.assertEqual(f.read(), before)
        self.assertFalse(page_ports.is_held(BIND, listed['pages'][0]['port']))
        self.assertEqual(self.status(self.recorded(self.four)[0]), 200)

    def test_a_home_whose_pages_cannot_be_hashed_lets_its_ports_go_and_the_others_are_served(self):
        document = fp.load(os.path.join(self.five, 'snapshots', 'page-001', 'index.json'))['entries']['GET https://www.example.test/guide/?lang=en']['file']
        os.remove(os.path.join(self.five, 'snapshots', 'page-001', document))
        process = self.serve(refused=('exam-5',))
        self.assertIn('not serving exam-5: ', self.said())
        self.assertFalse(any(page_ports.is_held(BIND, port) for port in self.recorded(self.five)))
        self.assertTrue(self.ready.startswith('ready 4 pages, '), self.ready)
        self.assertEqual((self.status(self.recorded(self.four)[0]), process.poll()), (200, None))
        time.sleep(1)
        self.assertEqual(self.said().count('not serving exam-5: '), 1)

    def test_a_recorded_address_that_is_no_longer_at_its_port_is_refused(self):
        with open(os.path.join(self.five, 'serve.json')) as f: listed = json.load(f)
        for page, address in zip(listed['pages'], [p['address'] for p in listed['pages']][::-1]): page['address'] = address
        fp.write_json(os.path.join(self.five, 'serve.json'), listed)
        self.serve(refused=('exam-5',))
        self.assertIn('not serving exam-5: ', self.said())

    def test_a_held_home_is_tried_again_and_said_once_and_leaves_none_of_its_ports_bound(self):
        low, high = self.recorded(self.five)
        with socket.create_server((BIND, high)):
            self.serve(refused=('exam-5',))
            self.assertFalse(page_ports.is_held(BIND, low), 'a home served in part')
            time.sleep(1)
        self.wait(lambda: page_ports.is_held(BIND, low) and page_ports.is_held(BIND, high), 'the freed home being served')
        self.wait(lambda: self.standing(self.five), 'its serve.json')
        self.assertEqual((self.status(low), self.said().count('not serving exam-5: ')), (200, 1), self.said())

    def test_a_home_that_a_reading_is_starting_is_left_to_it_until_it_is_done(self):
        low = self.recorded(self.five)[0]
        with open(os.path.join(self.five, snapshot_homes.STARTING), 'a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            self.serve(refused=('exam-5',))
            self.assertFalse(page_ports.is_held(BIND, low))
            self.assertIn('not serving exam-5: a reading is starting a server of it', self.said())
        self.wait(lambda: page_ports.is_held(BIND, low), 'the home being served')

    def test_the_services_own_home_recorded_otherwise_is_refused_and_the_others_are_served(self):
        base = held_ports.block(self, 2)
        self.record(self.first, first=base + 100)
        self.serve(refused=('frozen-pages',), base_port=base)
        self.assertIn('not serving frozen-pages: ', self.said())
        self.assertFalse(page_ports.is_held(BIND, base))
        self.assertEqual(self.status(self.recorded(self.four)[0]), 200)

    def test_the_services_own_home_with_nothing_recorded_is_served_from_its_base_port(self):
        base = held_ports.block(self, 2)
        self.serve(base_port=base)
        self.assertEqual(self.status(base), 200)

    def test_where_no_home_can_be_served_the_program_fails(self):
        self.name_rounds('gone')
        for name in ('page-000', 'page-001'): os.remove(os.path.join(self.first, 'snapshots', name, 'index.json'))
        done = subprocess.run(self.command(), capture_output=True, text=True, timeout=30, env={**os.environ, 'HOME': self.root})
        self.assertEqual(done.returncode, 1)
        self.assertIn('no home of saved pages can be served', done.stderr)

    def test_a_rounds_file_that_cannot_be_read_is_named_and_the_services_own_home_is_served(self):
        os.remove(self.rounds)
        self.serve()
        self.assertIn(f'no homes of {self.rounds}: ', self.said())
        self.assertTrue(self.ready.startswith('ready 2 pages, '), self.ready)

    def test_a_rounds_file_that_names_the_services_own_home_does_not_serve_it_twice(self):
        self.name_rounds('frozen-pages', 'exam-4')
        self.serve()
        self.assertTrue(self.ready.startswith('ready 4 pages, '), self.ready)
        self.assertNotIn('not serving', self.said())

    def test_a_home_whose_later_port_cannot_be_bound_has_closed_the_earlier_ones(self):
        low, high = self.recorded(self.five)
        closed, real = [], fp.SnapshotServer.server_close
        def close(server):
            if server.socket.fileno() >= 0 and server.socket.getsockname()[1]: closed.append(server.socket.getsockname()[1])
            real(server)
        with socket.create_server((BIND, high)), mock.patch.object(fp.SnapshotServer, 'server_close', close):      # closed by the call, not left to the collector
            with self.assertRaises(OSError): fp.servers_for(os.path.join(self.five, 'snapshots'), BIND, low)
        self.assertIn(low, closed)

    def test_a_server_over_a_home_of_its_own_takes_none_of_the_shared_ones(self):
        mine = os.path.join(self.root, 'mine')
        os.makedirs(mine); os.rename(os.path.join(self.first, 'snapshots'), os.path.join(mine, 'snapshots'))
        self.first = mine
        self.serve()
        self.assertFalse(page_ports.is_held(BIND, self.recorded(self.four)[0]))

    def test_a_port_taken_between_its_choice_and_the_bind_fails_the_start_and_names_the_home(self):
        """A11-1087: without the look at what was refused, the server says `ready` and the test reads a home nobody serves."""
        with socket.create_server((BIND, self.recorded(self.five)[1])):
            with self.assertRaisesRegex(AssertionError, 'not serving exam-5: '): self.serve()

    def test_without_rounds_one_home_is_served_and_it_is_not_the_standing_server(self):
        self.serve(rounds=False)
        self.assertFalse(page_ports.is_held(BIND, self.recorded(self.four)[0]))
        self.assertNotIn('standing', fp.load(os.path.join(self.first, 'serve.json'))['server'])

    def test_every_interface_is_refused(self):
        words = [w if w != BIND else '0.0.0.0' for w in self.command()]
        done = subprocess.run(words, capture_output=True, text=True, timeout=30, env={**os.environ, 'HOME': self.root})
        self.assertNotEqual(done.returncode, 0)
        self.assertIn('every interface', done.stderr)


class SharedRules(unittest.TestCase):
    def test_the_committed_rounds_file_names_the_homes_dev_loop_reads_from_it(self):
        named = snapshot_homes.rounds(COMMITTED_ROUNDS)
        self.assertEqual([found.snapshots for found in named], [dev_loop.snapshot_home(COMMITTED_ROUNDS, found.dir) for found in named])
        self.assertGreaterEqual(len([found for found in named if found.snapshots]), 2)

    def test_a_comment_names_no_home_and_a_line_without_snapshots_has_none(self):
        with tempfile.NamedTemporaryFile('w', suffix='.txt') as f:
            f.write('# a comment snapshots=no\n\nresults/x secondary\nresults/y snapshots=z\n'); f.flush()
            self.assertEqual(snapshot_homes.rounds(f.name), [('results/x', True, False, None, None), ('results/y', False, False, 'z', None)])

    def test_a_folder_that_is_a_path_is_refused(self):
        with tempfile.NamedTemporaryFile('w', suffix='.txt') as f:
            f.write('results/x snapshots=../y\n'); f.flush()
            with self.assertRaisesRegex(ValueError, 'at most 2 names'): snapshot_homes.rounds(f.name)

    def test_a_file_read_beside_the_modules_is_among_the_files_the_server_says_it_loaded(self):
        facts = served_by.server_facts(also=(COMMITTED_ROUNDS,))
        with open(COMMITTED_ROUNDS, 'rb') as f: blob = served_by.blob_hash(f.read())
        self.assertEqual(facts['files']['middleware/results/dev-loop/rounds.txt'], blob)
        with tempfile.NamedTemporaryFile() as outside: self.assertFalse([p for p in served_by.server_facts(also=(outside.name,))['files'] if p.startswith('..')])


if __name__ == '__main__': unittest.main()
