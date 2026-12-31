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
        with pq.held(self.queue) as queue: file = pq.take(queue, copy, now)
        return file and self.files.index(file)

    def done(self, copy, n, now=0.0, status=0, report=True, failure=None):
        folder = pq.folder_of(self.files[n])
        if report:
            write(os.path.join(folder, 'report.json'), {})
            write(os.path.join(folder, 'run.json'), {'workers': [{'failure': failure} if failure else {}]})
        with pq.held(self.queue) as queue: pq.done(queue, copy, self.files[n], status, now)
        return read(self.queue)

    def said(self):
        with open(self.log, encoding='utf-8') as f: return f.read()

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
        with pq.held(self.queue) as queue: self.assertTrue(pq.reclaim(queue))
        self.assertEqual(self.take(2), 0)
        self.done(2, 0)
        with pq.held(self.queue) as queue: self.assertFalse(pq.reclaim(queue))

    def test_no_more_loops_are_started_once_one_took_nothing(self):
        self.init(ports=(18100,))
        with pq.held(self.queue) as queue: self.assertFalse(pq.reclaim(queue))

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
        self.assertEqual(pt.idle_minutes(self.done(1, 0, now=360.0)), 4.0)


if __name__ == '__main__': unittest.main()
