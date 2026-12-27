"""A11-1057: the measurement of 8, 12 and 16 copies (capacity.py). The readings are stand-ins: no browser is started."""
import contextlib, io, json, os, sys, tempfile, time, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import capacity      # noqa: E402

GIB_KIB = 1024 * 1024
TICKS = os.sysconf('SC_CLK_TCK')


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f: f.write(text)


def one(at, busy=0.0, available=20, cpu=0.0, io_wait=0.0):
    return {'at': at, 'busy': busy, 'availableKib': int(available * GIB_KIB), 'cpuWait': cpu, 'ioWait': io_wait}


def records(folder, texts, port=18100):
    """A readings folder whose page on `port` told `texts`."""
    write(os.path.join(folder, capacity.BUILD, 'batches', 'pages-000', 'records-0.json'),
          json.dumps([{'kind': 'speech', 'cause': 'focus', 'text': text, 'page': 1, 'url': f'http://capture-host:{port}/'} for text in texts]))
    return folder


class Host(unittest.TestCase):
    def test_a_sample_is_the_busy_processor_time_the_memory_available_and_the_waits(self):
        with tempfile.TemporaryDirectory() as proc:
            write(os.path.join(proc, 'stat'), f'cpu  {TICKS} {TICKS} {TICKS} {90 * TICKS} {80 * TICKS} {TICKS} {TICKS} {TICKS} {70 * TICKS} 0\ncpu0 1 1 1 1 1 1 1 1 1 1\n')
            write(os.path.join(proc, 'meminfo'), 'MemTotal: 100 kB\nMemAvailable: 42 kB\n')
            write(os.path.join(proc, 'pressure', 'cpu'), 'some avg10=1.00 avg60=0.00 avg300=0.00 total=2500000\nfull avg10=0.00 avg60=0.00 avg300=0.00 total=9000000\n')
            write(os.path.join(proc, 'pressure', 'io'), 'some avg10=0.00 avg60=0.00 avg300=0.00 total=500000\nfull avg10=0.00 avg60=0.00 avg300=0.00 total=9000000\n')
            read = capacity.sample(proc)
        self.assertEqual({k: v for k, v in read.items() if k != 'at'}, {'busy': 6.0, 'availableKib': 42, 'cpuWait': 2.5, 'ioWait': 0.5})

    def test_memory_is_short_once_it_has_been_under_the_floor_for_the_whole_time(self):
        for samples, short in (([one(0, available=3), one(10, available=3)], False),
                               ([one(0, available=3), one(15, available=3)], True),
                               ([one(0, available=3), one(10, available=4), one(20, available=3)], False),
                               ([one(0, available=9), one(5, available=3.9), one(20, available=3.9)], True)):
            with self.subTest(samples=samples): self.assertEqual(capacity.short_of_memory(samples), short)

    def test_the_figures_of_a_reading_are_of_its_own_time_and_the_fall_is_from_before_it_was_started(self):
        samples = [one(0, busy=0, available=20),      # before the reading: only the memory's start is taken from it
                   one(100, busy=100, available=18, cpu=10, io_wait=1), one(105, busy=110, available=12, cpu=11, io_wait=1), one(110, busy=150, available=15, cpu=12, io_wait=3),
                   one(200, busy=900, available=1, cpu=99, io_wait=99)]      # the scoring after it
        self.assertEqual(capacity.host_figures(samples, 100, 110), {'cores': 5.0, 'cores95': 8.0, 'fallGib': 8.0, 'cpuWait': 0.2, 'ioWait': 0.2})
        self.assertEqual(capacity.host_figures(samples, 100, 100), {})

    def test_the_95th_percentile_is_the_nearest_rank(self):
        self.assertEqual((capacity.percentile(range(1, 101), 95), capacity.percentile([3, 1, 2], 95), capacity.percentile([7], 95)), (95, 3, 7))


class Reading(unittest.TestCase):
    def folder(self):
        made = tempfile.TemporaryDirectory(); self.addCleanup(made.cleanup)
        return made.name

    def finished(self, out, readings):
        write(os.path.join(out, 'pass.json'), json.dumps({'readings': readings}))
        write(os.path.join(readings, capacity.BUILD, 'times.json'), json.dumps({'startedAt': '2026-12-27T10:00:00Z', 'finishedAt': '2026-12-27T10:04:00Z', 'workers': 12}))
        write(os.path.join(out, 'copies.log'), ''.join(json.dumps({'kills': 0, 'peakMb': mb, 'limitMb': 2304, 'overLimit': over}) + '\n' for mb, over in ((1024, ['b']), (512, ['a', 'b']))))

    def test_a_finished_reading_has_its_time_its_copies_their_peaks_added_and_the_pages_over_the_limit(self):
        d = self.folder(); out, readings = os.path.join(d, 'out'), os.path.join(d, 'readings')
        self.finished(out, readings)
        start = capacity.seconds_of('2026-12-27T10:00:00Z')
        got = capacity.kept(out, [one(start - 5), one(start, busy=0), one(start + 240, busy=480)])
        self.assertEqual((got['seconds'], got['copies'], got['peaksGib'], got['over'], got['readings'], got['cores']), (240, 12, 1.5, ['a', 'b'], readings, 2.0))

    def test_a_reading_that_was_not_finished_has_no_speed_and_its_copies_are_read_where_it_stopped(self):
        d = self.folder(); out = os.path.join(d, 'out')
        write(os.path.join(f'{out}.unfinished', 'copies.log'), json.dumps({'kills': 0, 'peakMb': 2048, 'limitMb': 2304, 'overLimit': []}) + '\n')
        got = capacity.kept(out, [one(0, available=20), one(5, available=3)])
        self.assertEqual((got['readings'], got.get('seconds'), got['peaksGib'], got['fallGib']), (None, None, 2.0, 17.0))

    def read_with(self, body, sizes=None, only='18100', limit=None, floor=None):
        """One reading whose dev_loop.sh is the shell `body`."""
        d = self.folder()
        with mock.patch.object(capacity, 'command_of', lambda out, name, only, before: ['sh', '-c', body, 'sh', out, name]), mock.patch.object(capacity, 'SAMPLE_SECONDS', 0.05), \
                mock.patch.object(capacity, 'FLOOR_GIB', floor if floor is not None else capacity.FLOOR_GIB), mock.patch.object(capacity, 'FLOOR_SECONDS', 0.1), contextlib.redirect_stdout(io.StringIO()):
            return d, capacity.one_reading(d, 12, 1, only, 'before', time.time() + (limit or 60))

    def test_a_reading_is_given_its_copies_and_the_one_build_and_no_count_of_the_callers(self):
        with mock.patch.dict(os.environ, {'SHARDS': '3', 'WORKERS': '3'}):
            d, got = self.read_with('echo "$DEV_LOOP_COPIES $DEV_LOOP_BUILDS ${SHARDS:-none} ${WORKERS:-none}"; exit 3')
        with open(os.path.join(d, '12-1.log')) as f: self.assertEqual(f.read(), f'12 {capacity.BUILD_SPEC} none none\n')
        self.assertEqual((got['size'], got['status'], got['ended'], got['readings']), (12, 3, None, None))

    def test_the_reading_is_dev_loops_only_run_recorded_without_a_build_waiting_its_turn(self):
        self.assertEqual(capacity.command_of('/o', 'n', '18100,18106', '/b'),
                         ['sh', os.path.join(HERE, 'dev_loop.sh'), '/o', '--only', '18100,18106', '--before', '/b', '--record', '--no-build', '--pass', 'n', '--wait', '600'])

    def test_a_reading_is_ended_with_what_it_started_when_memory_stays_short_or_the_time_is_over(self):
        for name, asked, why in (('memory', {'floor': 10 ** 6}, 'GB of memory available for'), ('time', {'limit': 0.2}, 'minutes of the measurement were over')):
            with self.subTest(name):
                began = time.monotonic()
                d, got = self.read_with('sleep 30 & echo $! > "$1.child"; wait', **asked)
                self.assertLess(time.monotonic() - began, 20)
                self.assertIn(why, got['ended'])
                with open(os.path.join(d, '12-1.child')) as f: child = int(f.read())
                for _ in range(100):
                    if not os.path.exists(f'/proc/{child}') or ' Z ' in capacity.read(f'/proc/{child}/stat'): break
                    time.sleep(0.05)
                else: self.fail('what the reading started is still running')


class Order(unittest.TestCase):
    def measured(self, seconds, ended=None):
        """`run` with a stand-in for each reading, which takes `seconds[size]` seconds."""
        made = []

        def reading(folder, size, number, only, before, deadline):
            made.append((size, number))
            return {'size': size, 'number': number, 'ended': ended, 'status': 0, 'readings': None, 'over': [], 'peaksGib': None, 'seconds': seconds.get(size)}

        with tempfile.TemporaryDirectory() as d, mock.patch.object(capacity, 'one_reading', reading), contextlib.redirect_stdout(io.StringIO()):
            capacity.run(os.path.join(d, 'out'), '18100', 'before', 24)
        return made

    def test_each_size_is_read_twice_in_an_order_that_turns_back(self):
        self.assertEqual(self.measured({8: 240, 12: 200, 16: 180}), [(8, 1), (12, 1), (16, 1), (16, 2), (12, 2), (8, 2)])

    def test_16_copies_are_not_read_where_12_were_no_faster_than_8(self):
        for seconds in ({8: 240, 12: 240}, {8: 240, 12: 300}, {8: 240}):
            with self.subTest(seconds): self.assertEqual(self.measured(seconds), [(8, 1), (12, 1), (12, 2), (8, 2)])

    def test_a_stopped_measurement_reads_nothing_more(self):
        self.assertEqual(self.measured({8: 240}, ended='stopped'), [(8, 1)])

    def test_nothing_is_started_once_the_time_is_over(self):
        with mock.patch.object(capacity, 'LIMIT_SECONDS', -1): self.assertEqual(self.measured({8: 240}), [])


class Table(unittest.TestCase):
    def run_of(self, size, readings, seconds=240, **more):
        return {'size': size, 'status': 0, 'ended': None, 'readings': readings, 'over': [], 'peaksGib': 9.0, 'seconds': seconds, 'cores': 6.6, 'cores95': 11.7, 'fallGib': 7.1, 'cpuWait': 0.25, 'ioWait': 0.04, **more}

    def test_a_row_for_each_reading_and_the_speech_against_the_8_copy_readings(self):
        with tempfile.TemporaryDirectory() as d:
            same = [records(os.path.join(d, f'same-{n}'), ['link, home']) for n in range(3)]
            other = [records(os.path.join(d, f'other-{n}'), ['link, away']) for n in range(2)]
            text = capacity.table({'pages': 1, 'runs': [self.run_of(8, same[0]), self.run_of(12, other[0], seconds=200), self.run_of(16, None, over=['x'], status=1, seconds=None),
                                                       self.run_of(16, same[2], ended='under 4 GB of memory available for 15 s'), self.run_of(12, other[1]), self.run_of(8, same[1])]})
        lines = text.splitlines()
        self.assertEqual(lines[2], '| 8 | 15 | 4.0 | 6.6 | 11.7 | 7.1 | 9.0 | 25% | 4% | 0 | 0 |  |')
        self.assertEqual(lines[3], '| 12 | 18 | 3.3 | 6.6 | 11.7 | 7.1 | 9.0 | 25% | 4% | 1 | 0 |  |')
        self.assertEqual(lines[4], '| 16 | - | - | 6.6 | 11.7 | 7.1 | 9.0 | 25% | 4% | - | 1 | not kept (exit 1) |')
        self.assertIn('| under 4 GB of memory available for 15 s |', lines[5])
        self.assertIn('12 copies against the two 8-copy readings, 2 reading(s), 1 pages: 0 same, 0 unsteady, 1 differs, 0 missing', lines)
        self.assertIn('16 copies against the two 8-copy readings, 1 reading(s), 1 pages: 1 same, 0 unsteady, 0 differs, 0 missing', lines)

    def test_the_8_copy_readings_are_told_against_each_other_and_a_page_unlike_one_of_them_only_is_not_counted(self):
        with tempfile.TemporaryDirectory() as d:
            first, second = records(os.path.join(d, 'a'), ['link, home']), records(os.path.join(d, 'b'), ['link, away'])
            sized = records(os.path.join(d, 'c'), ['link, away'])
            rows = capacity.table({'pages': 1, 'runs': [self.run_of(8, first), self.run_of(12, sized), self.run_of(8, second)]}).splitlines()
        self.assertEqual([row.split('|')[10].strip() for row in rows[2:5]], ['1', '0', '1'])

    def test_with_one_8_copy_reading_nothing_is_told_against_it_that_it_is_itself(self):
        with tempfile.TemporaryDirectory() as d:
            text = capacity.table({'pages': 1, 'runs': [self.run_of(8, records(os.path.join(d, 'a'), ['x']))]})
        self.assertEqual(text.splitlines()[2].split('|')[10].strip(), '-')
        self.assertNotIn('against the two', text)


if __name__ == '__main__': unittest.main()
