"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_page_queue.py'   (from the repository root)

A11-1150: the pages of a build's reading, which the copies take one at a time: the order, a copy that dies, the runs that are the reading and a copy over the memory limit. Stand-ins and no browser."""
import contextlib, io, json, os, tempfile, unittest
from unittest import mock

import quiet_monitoring  # noqa: F401
import page_queue as pq
import page_times as pt

BUILD = '160.0.8195.19'


def write(path, value):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f: json.dump(value, f)


def read(path):
    with open(path, encoding='utf-8') as f: return json.load(f)


class Queue(unittest.TestCase):
    PORTS = (18100, 18101, 18102, 18103)

    def setUp(self):
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup)
        self.d = folder.name
        self.times, self.queue = os.path.join(self.d, 'times.json'), os.path.join(self.d, 'queue.json')
        self.log, self.copies = os.path.join(self.d, 'read.log'), os.path.join(self.d, 'copies.log')
        patched = mock.patch.object(pt, 'TIMES', self.times); patched.start(); self.addCleanup(patched.stop)
        quiet = contextlib.redirect_stderr(io.StringIO()); quiet.__enter__(); self.addCleanup(quiet.__exit__, None, None, None)

    def init(self, ports=PORTS, times=None, copies=2, host='10.1.2.3'):
        if times: write(self.times, {'builds': {BUILD: {f'http://capture-host:{port}/': s for port, s in times.items()}}, 'rest': {}})
        self.files = [os.path.join(self.d, 'batches', f'pages-{n:03}.json') for n in range(len(ports))]
        for file, port in zip(self.files, ports): write(file, [{'address': f'http://{host}:{port}/'}])
        pq.init(self.queue, BUILD, copies, self.log, self.copies, host, self.files)
        return read(self.queue)

    def take(self, copy, now=0.0):
        with pq.held(self.queue) as queue: taken = pq.take([queue], copy, now)
        return taken and self.files.index(taken[1])

    def done(self, copy, n, now=0.0, status=0, report=True, failure=None):
        folder = pq.folder_of(self.files[n])
        if report:
            write(os.path.join(folder, 'report.json'), {})
            write(os.path.join(folder, 'run.json'), {'workers': [{'failure': failure} if failure else {}]})
        with pq.held(self.queue) as queue: pq.done(queue, copy, self.files[n], status, now)
        return read(self.queue)

    def said(self):
        with open(self.log, encoding='utf-8') as f: return f.read()

    def test_a_run_whose_browser_did_not_start_is_dead_though_it_left_a_report(self):
        self.init()
        for n, message in enumerate(("Error: browserType.launch: Executable doesn't exist at /no/browser", 'Error: page.goto: net::ERR_ABORTED')):
            folder = pq.folder_of(self.files[n])
            write(os.path.join(folder, 'run.json'), {'workers': []})
            # Playwright nests a file's suite over its describes'
            write(os.path.join(folder, 'report.json'), {'suites': [{'suites': [{'specs': [{'title': 'keyboard walk of http://capture-host:18100/', 'tests': [{'results': [{'errors': [{'message': message}]}]}]}]}]}]})
        self.assertEqual(pq.why_dead(self.files[0], 0), ('its browser did not start', False))
        self.assertEqual(pq.why_dead(self.files[1], 0), (None, True), 'a test that fails is a reading too')

    def test_a_page_with_no_time_goes_first_and_then_the_slowest(self):
        self.init(times={18100: 10, 18101: 300, 18103: 40})
        self.assertEqual([self.take(1), self.take(2), self.take(1), self.take(2), self.take(1)], [2, 1, 3, 0, None])

    def test_the_time_of_another_build_stands_in_and_the_same_build_comes_before_it(self):
        write(self.times, {'builds': {BUILD: {'http://capture-host:18100/': 5}, '159.0.1.2': {'http://capture-host:18100/': 900, 'http://capture-host:18101/': 50}}, 'rest': {}})
        self.init(ports=(18100, 18101))
        self.assertEqual([self.take(1), self.take(1)], [1, 0])

    def test_a_file_of_times_that_cannot_be_read_leaves_the_set_in_its_order_and_is_left_as_it_is(self):
        with open(self.times, 'w') as f: f.write('{"builds": ')
        self.init()
        self.assertEqual([self.take(1) for _ in self.PORTS], [0, 1, 2, 3])
        with open(self.times) as f: self.assertEqual(f.read(), '{"builds": ')

    def test_a_page_run_that_ends_whole_is_kept_with_its_time(self):
        self.init(ports=(18100,)); self.take(1, now=100.0)
        page = self.done(1, 0, now=170.0)['pages'][self.files[0]]
        self.assertEqual((page['state'], page['seconds']), ('kept', 70.0))

    def test_the_time_a_page_waited_for_room_is_not_its_own_and_is_still_a_busy_copys(self):
        """A11-1197. Only the lines of this copy's runs of this page count, and one with no wait counts as none."""
        self.init(ports=(18100,))
        def line(copy, **more):
            with open(self.copies, 'a') as f: f.write(json.dumps({'copy': str(copy), 'blamed': [], **more}) + '\n')
        line(1, waited=500)      # an earlier page's
        self.take(1, now=100.0)
        line(2, waited=900); line(1, waited=30); line(1); line(1, waited=5)
        queue = self.done(1, 0, now=170.0)
        self.assertEqual((queue['pages'][self.files[0]]['seconds'], queue['busy']), (35.0, 70.0))

    def test_a_page_that_died_goes_to_another_copy_first_and_its_run_is_moved_aside(self):
        for how in ({'report': False}, {'status': 1}, {'failure': 'killed'}):
            with self.subTest(how):
                self.init(); self.take(1, now=1.0); self.take(2, now=1.0)
                self.done(1, 0, **how)
                self.assertFalse(os.path.exists(pq.folder_of(self.files[0])))
                self.assertEqual(self.take(1), 2, 'the copy it died on does not take it')
                self.assertEqual(self.take(2), 0, 'it is at the front')
                self.assertIn('copy 1 died on page 18100: read again by copy 2', self.said())

    def test_a_second_death_is_not_read_again_and_a_failed_runtime_is_joined_so_that_the_reading_is_spoiled(self):
        for how, state, wrong in (({'report': False}, 'lost', ['page 18100 was not read']), ({'failure': 'killed'}, 'spoiled', [])):
            with self.subTest(state):
                self.init(ports=(18100,)); self.take(1); self.done(1, 0, **how); self.take(2)
                queue = self.done(2, 0, **how)
                self.assertEqual((queue['pages'][self.files[0]]['state'], queue['pending'], pq.kept(queue)[1]), (state, [], wrong))
                self.assertIsNone(self.take(3))

    def test_a_page_refused_at_the_memory_limit_twice_is_told_as_that_and_not_as_a_failed_runtime(self):
        for refused, reason in ((True, 'memory-limit'), (False, 'runtime-failed')):
            told = []
            with self.subTest(reason), mock.patch.object(pq.copy_limit, 'report', lambda event, **fields: told.append(fields['reason'])):
                if os.path.exists(self.copies): os.remove(self.copies)
                self.init(ports=(18100,))
                for copy in (1, 2):
                    self.take(copy)
                    if refused:
                        with open(self.copies, 'a') as f: f.write(json.dumps({'copy': str(copy), 'blamed': [], 'refused': True}) + '\n')
                    self.done(copy, 0, report=False)
                self.assertEqual(told, [reason])

    def test_a_loop_that_ended_with_its_page_leaves_it_to_one_more_loop(self):
        self.init(ports=(18100,)); self.take(1)
        with pq.held(self.queue) as queue: self.assertTrue(pq.reclaim([queue]))
        self.assertEqual(self.take(2), 0)
        self.done(2, 0)
        with pq.held(self.queue) as queue: self.assertFalse(pq.reclaim([queue]))

    def test_no_more_loops_are_started_once_one_took_nothing(self):
        self.init(ports=(18100,))
        with pq.held(self.queue) as queue: self.assertFalse(pq.reclaim([queue]))

    def test_every_page_has_exactly_one_run_in_the_set_s_order_whatever_the_order_they_were_read_in(self):
        self.init(times={18100: 10, 18101: 300, 18102: 20, 18103: 40})
        for _ in self.PORTS: self.done(1, self.take(1))
        folders, wrong = pq.kept(read(self.queue))
        self.assertEqual((folders, wrong), ([pq.folder_of(f) for f in self.files], []))

    def test_a_page_not_read_and_a_page_in_the_set_twice_are_refused(self):
        self.init(ports=(18100, 18100, 18101)); self.done(1, self.take(1)); self.done(1, self.take(1))
        self.assertEqual(pq.kept(read(self.queue))[1], ['page 18101 was not read', 'page 18100 is in the set twice'])

    def blamed(self, copy, port):
        with open(self.copies, 'a') as f: f.write(json.dumps({'copy': str(copy), 'blamed': [f'http://10.1.2.3:{port}/']}) + '\n')

    def test_the_third_page_one_copy_was_over_the_limit_on_ends_the_reading_and_no_more_are_taken(self):
        with open(self.copies, 'w') as f: f.write(json.dumps({'copy': '1', 'blamed': ['http://10.1.2.3:1/', 'http://10.1.2.3:2/', 'http://10.1.2.3:3/']}) + '\n')      # an earlier build's
        self.init(ports=(*self.PORTS, 18104))
        self.blamed(2, 18109)
        for n, port in enumerate(self.PORTS[:3]):
            self.assertEqual(self.take(1), n)
            self.blamed(1, port)
            self.assertEqual(self.done(1, n)['refused'], n == 2)
        self.assertIsNone(self.take(2))
        self.assertIn('the reading is refused: processes were killed at the memory limit on http://10.1.2.3:18100/', self.said())
        self.assertEqual(pq.kept(read(self.queue))[1][0], 'it was refused')

    def test_the_idle_copy_minutes_are_the_copies_times_the_span_less_the_time_on_pages(self):
        self.init(ports=(18100, 18101), copies=2)
        self.take(1, now=60.0); self.take(2, now=60.0)
        self.done(2, 1, now=120.0)
        self.assertEqual(pt.idle_minutes([self.done(1, 0, now=360.0)]), 4.0)


class Queues(unittest.TestCase):
    """A11-1194: a queue for each build, and the copies take across them."""
    NEWER, OLDER = BUILD, '159.0.8154.6'

    def setUp(self):
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup)
        self.d = folder.name
        self.copies = os.path.join(self.d, 'copies.log')
        patched = mock.patch.object(pt, 'TIMES', os.path.join(self.d, 'times.json')); patched.start(); self.addCleanup(patched.stop)
        quiet = contextlib.redirect_stderr(io.StringIO()); quiet.__enter__(); self.addCleanup(quiet.__exit__, None, None, None)

    def init(self, newer, older, times):
        """Two queues, of the ports `newer` and `older`, with the seconds `times` has for each build's ports."""
        write(pt.TIMES, {'builds': {build: {f'http://capture-host:{port}/': s for port, s in of.items()} for build, of in times.items()}, 'rest': {}})
        paths = []
        for build, ports in ((self.NEWER, newer), (self.OLDER, older)):
            files = [os.path.join(self.d, build, f'pages-{n:03}.json') for n in range(len(ports))]
            for file, port in zip(files, ports): write(file, [{'address': f'http://10.1.2.3:{port}/'}])
            paths.append(os.path.join(self.d, f'queue-{build}.json'))
            pq.init(paths[-1], build, 2, os.path.join(self.d, f'read-{build}.log'), self.copies, '10.1.2.3', files)
        return paths

    def run_cli(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out): pq.main([str(a) for a in argv])
        return out.getvalue().strip()

    def take(self, paths, copy):
        """(the build, the page file) the copy takes, or None."""
        said = self.run_cli('take', copy, *paths)
        if not said: return None
        queue, file = said.split(' ')
        return read(queue)['build'], file

    def port(self, taken): return taken and pt.port(read(taken[1])[0]['address'])

    def done(self, copy, taken, report=True):
        build, file = taken
        if report:
            for name in ('report.json', 'run.json'): write(os.path.join(pq.folder_of(file), name), {})
        self.run_cli('done', os.path.join(self.d, f'queue-{build}.json'), copy, file, 0)

    def order(self, paths):
        return [(taken[0], self.port(taken)) for taken in iter(lambda: self.take(paths, 1), None)]

    def test_a_page_with_no_time_goes_first_then_the_slowest_of_either_build_and_a_tie_to_the_one_named_first(self):
        paths = self.init((1, 2), (1, 2, 3), {self.NEWER: {1: 50, 2: 300}, self.OLDER: {1: 200, 2: 300}})
        self.assertEqual(self.order(paths), [(self.OLDER, '3'), (self.NEWER, '2'), (self.OLDER, '2'), (self.OLDER, '1'), (self.NEWER, '1')])

    def test_a_page_that_died_goes_before_every_page_of_either_build(self):
        paths = self.init((1, 2), (3, 4), {self.NEWER: {1: 900, 2: 800}, self.OLDER: {3: 700, 4: 10}})
        for _ in range(3): taken = self.take(paths, 1)
        self.assertEqual(self.port(taken), '3')
        self.done(1, taken, report=False)
        self.assertEqual(self.port(self.take(paths, 2)), '3')

    def blame(self, copy, *ports):
        with open(self.copies, 'a') as f: f.write(json.dumps({'copy': str(copy), 'blamed': [f'http://10.1.2.3:{port}/' for port in ports]}) + '\n')

    def test_pages_over_the_memory_limit_in_one_build_are_not_counted_in_the_other(self):
        paths = self.init((1, 2, 3, 4), (5, 6, 7, 8), {self.NEWER: {1: 900, 2: 700, 3: 500, 4: 300}, self.OLDER: {5: 800, 6: 600, 7: 400, 8: 200}})
        for n in range(4):      # one copy, over the limit on two pages of each build, in turn
            taken = self.take(paths, 1); self.blame(1, self.port(taken)); self.done(1, taken)
        self.assertEqual([read(path)['refused'] for path in paths], [False, False])

    def test_a_refused_build_gives_no_more_pages_and_the_other_goes_on(self):
        paths = self.init((1, 2, 3, 4), (5, 6), {self.NEWER: {1: 900, 2: 800, 3: 700, 4: 600}, self.OLDER: {5: 20, 6: 10}})
        for _ in range(3):
            taken = self.take(paths, 1); self.blame(1, self.port(taken)); self.done(1, taken)
        self.assertEqual([read(path)['refused'] for path in paths], [True, False])
        for port in ('5', '6'):
            taken = self.take(paths, 1); self.assertEqual((taken[0], self.port(taken)), (self.OLDER, port)); self.done(1, taken)
        self.assertEqual(self.run_cli('reclaim', *paths), '')      # what the refused build has pending asks for no loop

    def test_one_more_loop_is_started_for_what_is_left_of_any_build_and_every_build_is_reclaimed(self):
        paths = self.init((1,), (2,), {})
        self.take(paths, 1); self.take(paths, 2)      # both loops end with their page
        self.assertEqual(self.run_cli('reclaim', *paths), 'more')
        self.assertEqual([read(path)['pages'][read(path)['set'][0]]['deaths'] for path in paths], [1, 1])
        for _ in paths: self.done(3, self.take(paths, 3))
        self.assertEqual(self.run_cli('reclaim', *paths), '')

    def test_loops_that_died_on_one_build_s_pages_leave_the_other_s_to_one_more_loop(self):
        paths = self.init((1,), (2,), {self.NEWER: {1: 900}, self.OLDER: {2: 10}})
        for copy in (1, 2):      # each loop ends with the newer build's page, before it reaches the older's
            self.assertEqual(self.port(self.take(paths, copy)), '1')
            self.assertEqual(self.run_cli('reclaim', *paths), 'more')
        self.assertEqual(self.port(self.take(paths, 3)), '2')

    def test_the_idle_minutes_of_queues_read_together_are_told_of_the_one_whose_page_ended_last(self):
        paths = self.init((1,), (2,), {})
        for path, start, end in zip(paths, (100.0, 160.0), (460.0, 280.0)):
            write(path, {**read(path), 'firstStart': start, 'lastEnd': end, 'busy': end - start})
        said = [self.run_cli('idle', path, '--among', *paths) for path in paths]
        self.assertEqual(said, ['4.0', '0.0'])      # 2 copies for 6 minutes, less 6 and 2 on pages
        self.assertEqual(self.run_cli('idle', paths[1]), '2.0')      # one queue by itself


if __name__ == '__main__': unittest.main()
