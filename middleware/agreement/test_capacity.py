"""A11-1057: the measurement of 8, 12 and 16 copies (capacity.py). The readings are stand-ins: no browser is started."""
import contextlib, fcntl, io, json, os, signal, subprocess, sys, tempfile, time, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import capacity      # noqa: E402
import reading_turn      # noqa: E402

GIB_KIB = 1024 * 1024
TICKS = os.sysconf('SC_CLK_TCK')


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f: f.write(text)


def one(at, busy=0.0, available=20, cpu=0.0, io_wait=0.0, **more):
    return {'at': at, 'busy': busy, 'availableKib': int(available * GIB_KIB), 'cpuWait': cpu, 'ioWait': io_wait, **more}


def process(proc, pid, parent, words, ticks=0):
    write(os.path.join(proc, str(pid), 'stat'), f'{pid} (a b) S {parent} ' + '0 ' * 9 + f'{ticks} 0 0 0 0 0\n')
    write(os.path.join(proc, str(pid), 'cmdline'), words.replace(' ', '\0') + '\0')


@contextlib.contextmanager
def no_turn(): yield


def records(folder, texts, port=18100):
    """A readings folder whose page on `port` told `texts`."""
    write(os.path.join(folder, capacity.BUILD, 'batches', 'pages-000', 'records-0.json'),
          json.dumps([{'kind': 'speech', 'cause': 'focus', 'text': text, 'page': 1, 'url': f'http://capture-host:{port}/'} for text in texts]))
    return folder


class Host(unittest.TestCase):
    def test_a_sample_is_the_processor_the_memory_the_waits_the_load_and_the_drives_counts(self):
        with tempfile.TemporaryDirectory() as proc:
            write(os.path.join(proc, 'stat'), f'cpu  {TICKS} {TICKS} {TICKS} {90 * TICKS} {80 * TICKS} {TICKS} {TICKS} {TICKS} {70 * TICKS} 0\ncpu0 1 1 1 1 1 1 1 1 1 1\n')
            write(os.path.join(proc, 'meminfo'), 'MemTotal: 100 kB\nMemAvailable: 42 kB\n')
            write(os.path.join(proc, 'loadavg'), '3.50 1.00 1.00 1/2 3\n')
            write(os.path.join(proc, 'diskstats'), '   8 0 sda 1 2 3 4 5 6 7 8 9 10 11\n 252 0 dm-0 1 0 2 3 40 0 4096 500 0 600 700\n')
            write(os.path.join(proc, 'pressure', 'cpu'), 'some avg10=1.00 avg60=0.00 avg300=0.00 total=2500000\nfull avg10=0.00 avg60=0.00 avg300=0.00 total=9000000\n')
            write(os.path.join(proc, 'pressure', 'io'), 'some avg10=0.00 avg60=0.00 avg300=0.00 total=500000\nfull avg10=0.00 avg60=0.00 avg300=0.00 total=250000\n')
            read = capacity.sample(proc, (252, 0))
            no_drive = capacity.sample(proc, (1, 1))
        self.assertEqual({k: v for k, v in read.items() if k != 'at'}, {'busy': 6.0, 'availableKib': 42, 'cpuWait': 2.5, 'ioWait': 0.5, 'ioFull': 0.25, 'load': 3.5, 'others': {}, 'writes': 40, 'writeMs': 500, 'writtenMib': 2.0, 'diskMs': 600})
        self.assertNotIn('writes', no_drive)

    def test_the_drive_figures_are_the_time_a_write_took_over_the_window_and_at_the_95th_percentile(self):
        window = [one(0, load=2, ioFull=0, writes=0, writeMs=0, writtenMib=0, diskMs=0), one(5, load=4, ioFull=1, writes=10, writeMs=50, writtenMib=10, diskMs=2500),
                  one(10, load=6, ioFull=2, writes=20, writeMs=2050, writtenMib=40, diskMs=5000), one(15, load=8, ioFull=3, writes=20, writeMs=2050, writtenMib=60, diskMs=7500)]
        self.assertEqual(capacity.drive_figures(window), {'load': 5.0, 'ioFull': 0.2, 'writeMs': 102.5, 'writeMs95': 200.0, 'writeMibS': 4.0, 'diskBusy': 0.5})
        self.assertEqual(capacity.drive_figures([one(0), one(5)]), {})
        self.assertNotIn('writeMs', capacity.drive_figures(window[2:]))

    def test_the_suites_and_readings_of_others_are_found_and_this_measurements_own_are_not(self):
        with tempfile.TemporaryDirectory() as proc:
            process(proc, 1, 0, '/sbin/init')
            process(proc, 10, 1, 'zsh -c atomaut')
            process(proc, 11, 10, 'python3 capacity.py run', ticks=900)
            process(proc, 12, 11, 'sh /x/dev_loop.sh --in-scope', ticks=900)
            process(proc, 20, 1, 'python3 -m unittest test_x', ticks=TICKS)
            process(proc, 21, 20, 'chromium', ticks=2 * TICKS)
            process(proc, 30, 1, '/usr/bin/node /y/node_modules/playwright/cli.js test', ticks=0)
            process(proc, 31, 1, 'sh /z/dev_loop.sh out --only 1', ticks=0)
            process(proc, 32, 1, 'python3 /z/reading_turn.py start x -- sh /z/dev_loop.sh out', ticks=0)
            process(proc, 33, 1, '/usr/bin/claude Run python3 -m unittest', ticks=0)
            process(proc, 34, 1, 'python3 frozen_pages.py serve', ticks=0)
            found = capacity.others(proc, 11)
        self.assertEqual(found, {'20': ['-m unittest', 3.0], '30': ['cli.js test', 0.0], '31': ['dev_loop.sh', 0.0]})

    def test_what_overlapped_is_what_used_the_processor_between_two_samples(self):
        samples = [one(0, others={'1': ['rstest', 50.0], '2': ['dev_loop.sh', 7.0]}), one(5, others={'1': ['rstest', 50.5], '2': ['dev_loop.sh', 7.0], '3': ['-m unittest', 2.0]})]
        self.assertEqual(capacity.overlapping(samples), ['-m unittest'])
        self.assertEqual(capacity.overlapping(samples[:1] + [one(5, others={'1': ['rstest', 51.0]})]), ['rstest'])

    def test_the_host_is_waited_for_until_nothing_overlaps_it_and_not_past_the_time(self):
        told = iter([({'overlapped': ['rstest']}, None), ({'overlapped': [], 'load': 1}, None)])
        with mock.patch.object(capacity, 'host_before', lambda: next(told)), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(capacity.quiet_host(time.time() + 60), {'overlapped': [], 'load': 1})
            self.assertIsNone(capacity.quiet_host(time.time() - 1))

    def test_the_host_before_a_reading_is_watched_for_its_whole_time(self):
        samples = iter([one(0), one(20, busy=20), one(30, busy=30)])
        with mock.patch.object(capacity, 'sample', lambda: next(samples)), mock.patch.object(capacity, 'SAMPLE_SECONDS', 0):
            figures, last = capacity.host_before()
        self.assertEqual((figures['cores'], last['at']), (1.0, 30))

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
        self.assertEqual(capacity.host_figures(samples, 100, 110), {'cores': 5.0, 'cores95': 8.0, 'fallGib': 8.0, 'cpuWait': 0.2, 'ioWait': 0.2, 'overlapped': []})
        self.assertEqual(capacity.host_figures(samples, 100, 100), {})

    def test_the_95th_percentile_is_the_nearest_rank(self):
        self.assertEqual((capacity.percentile(range(1, 101), 95), capacity.percentile([3, 1, 2], 95), capacity.percentile([7], 95)), (95, 3, 7))


class Reading(unittest.TestCase):
    def folder(self):
        made = tempfile.TemporaryDirectory(); self.addCleanup(made.cleanup)
        return made.name

    def read_pages(self, d):
        """A reading `n` of the loop home `d` whose pages were all read, with its out dir."""
        out, readings = os.path.join(d, 'out'), os.path.join(d, 'readings', 'pass-n')
        write(os.path.join(readings, capacity.BUILD, 'times.json'), json.dumps({'startedAt': '2026-12-27T10:00:00Z', 'finishedAt': '2026-12-27T10:04:00Z', 'workers': 12}))
        write(os.path.join(out, 'copies.log'), ''.join(json.dumps({'kills': 0, 'peakMb': mb, 'limitMb': 2304, 'overLimit': over}) + '\n' for mb, over in ((1024, ['b']), (512, ['a', 'b']))))
        return out, readings

    def test_a_reading_has_its_time_its_copies_their_peaks_added_and_the_pages_over_the_limit(self):
        d = self.folder(); out, readings = self.read_pages(d)
        start = capacity.seconds_of('2026-12-27T10:00:00Z')
        with mock.patch.dict(os.environ, {'DEV_LOOP_HOME': d}):
            got = capacity.kept(out, 'n', [one(start - 600, available=4), one(start - 5, available=20), one(start, busy=0, available=19), one(start + 240, busy=480, available=12)])
            os.rename(out, f'{out}.unfinished')      # ended while it was scored: its pages were read
            unscored = capacity.kept(out, 'n', [one(start), one(start + 240)])
        self.assertEqual((got['seconds'], got['copies'], got['peaksGib'], got['over'], got['readings'], got['cores'], got['fallGib']), (240, 12, 1.5, ['a', 'b'], readings, 2.0, 8.0))
        self.assertEqual((unscored['seconds'], unscored['peaksGib']), (240, 1.5))

    def test_a_reading_whose_pages_were_not_all_read_has_no_speed_and_no_figure_of_some_of_its_copies(self):
        d = self.folder(); out = os.path.join(d, 'out')
        write(os.path.join(f'{out}.unfinished', 'copies.log'), json.dumps({'kills': 0, 'peakMb': 2048, 'limitMb': 2304, 'overLimit': []}) + '\n')
        with mock.patch.dict(os.environ, {'DEV_LOOP_HOME': d}): got = capacity.kept(out, 'n', [one(0, available=20), one(5, available=3)])
        self.assertEqual((got['readings'], got.get('seconds'), got['peaksGib'], got['over'], got['fallGib']), (None, None, None, None, 17.0))

    def test_the_readings_are_in_the_home_dev_loop_sh_names(self):
        with mock.patch.dict(os.environ, {'DEV_LOOP_HOME': ''}):
            self.assertEqual(capacity.readings_of('n'), os.path.expanduser('~/.local/share/a11ign/dev-loop/readings/pass-n'))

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
                         ['sh', os.path.join(HERE, 'dev_loop.sh'), '/o', '--only', '18100,18106', '--before', '/b', '--record', '--no-build', '--pass', 'n', '--wait', '7200'])

    def test_a_reading_is_ended_with_what_it_started_when_memory_stays_short_or_the_time_is_over(self):
        for name, asked, why in (('memory', {'floor': 10 ** 6}, 'GB of memory available for'), ('time', {'limit': 0.2}, 'minutes of the measurement were over')):
            with self.subTest(name):
                began = time.monotonic()
                d, got = self.read_with('echo "== 1 reading in 160"; sleep 30 & echo $! > "$1.child"; wait', **asked)
                self.assertLess(time.monotonic() - began, 20)
                self.assertIn(why, got['ended'])
                self.ended(os.path.join(d, '12-1.child'))

    def test_memory_that_is_short_before_the_copies_are_started_ends_nothing(self):
        d, got = self.read_with('sleep 1; exit 0', floor=10 ** 6)
        self.assertEqual((got['ended'], got['status']), (None, 0))

    def test_a_signal_that_ends_the_measurement_ends_its_reading_too(self):
        d = self.folder(); child = os.path.join(d, 'child')
        samples = iter([one(0)])

        def sampled():
            try: return next(samples)
            except StopIteration:
                if not os.path.exists(child): return one(1)
                raise SystemExit(143) from None

        with mock.patch.object(capacity, 'sample', sampled), mock.patch.object(capacity, 'SAMPLE_SECONDS', 0.05), self.assertRaises(SystemExit):
            capacity.watched(['sh', '-c', 'sleep 30 & echo $! > "$0.new"; mv "$0.new" "$0"; wait', child], dict(os.environ), os.path.join(d, 'log'), time.time() + 60)
        self.ended(child)

    def ended(self, note):
        with open(note) as f: pid = int(f.read())
        for _ in range(100):
            if not os.path.exists(f'/proc/{pid}') or ' Z ' in capacity.read(f'/proc/{pid}/stat'): return
            time.sleep(0.05)
        self.fail('what the reading started is still running')

    def test_a_reading_is_named_apart_from_one_of_an_earlier_measurement_in_a_folder_of_the_same_name(self):
        d, _ = self.read_with('echo "$2"')
        with open(os.path.join(d, '12-1.log')) as f: self.assertRegex(f.read(), rf'^{os.path.basename(d)}-12-1-\d+\n$')

    def test_a_hangup_and_a_termination_end_the_script_so_that_its_reading_is_ended(self):
        with mock.patch.object(capacity, 'page_count', lambda *_: 24), mock.patch.object(capacity, 'run'):
            for number in (signal.SIGTERM, signal.SIGHUP):
                previous = signal.getsignal(number)
                self.addCleanup(signal.signal, number, previous)
                signal.signal(number, signal.SIG_DFL)
                capacity.main(['run', 'out', '--only', '1', '--before', 'b'])
                handler = signal.getsignal(number)
                signal.signal(number, previous)
                with self.subTest(number), self.assertRaises(SystemExit) as ended: handler(number, None)
                self.assertEqual(ended.exception.code, 128 + number)

    def test_fewer_pages_than_the_most_copies_are_not_measured(self):
        with mock.patch.object(capacity, 'page_count', lambda *_: 15), mock.patch.object(capacity, 'run') as ran, self.assertRaises(SystemExit) as refused:
            capacity.main(['run', 'out', '--only', '1', '--before', 'b'])
        self.assertIn('15 pages are fewer than 16 copies', str(refused.exception))
        ran.assert_not_called()


class Order(unittest.TestCase):
    def measured(self, seconds, overlapped=(), limit=None):
        """`run` with a stand-in for the turn, the host and each reading, which takes `seconds[size]` seconds; `overlapped` are the places in the order made that something overlapped."""
        made = []

        def reading(folder, size, number, only, before, deadline):
            made.append((size, number))
            return {'size': size, 'number': number, 'ended': None, 'status': 0, 'readings': None, 'over': [], 'peaksGib': None, 'seconds': seconds.get(size), 'overlapped': ['rstest'] if len(made) - 1 in overlapped else []}

        with tempfile.TemporaryDirectory() as d, mock.patch.object(capacity, 'one_reading', reading), mock.patch.object(capacity, 'the_turn', no_turn), \
                mock.patch.object(capacity, 'quiet_host', lambda deadline: None if time.time() >= deadline else {'load': 1}), \
                mock.patch.object(capacity, 'LIMIT_SECONDS', capacity.LIMIT_SECONDS if limit is None else limit), contextlib.redirect_stdout(io.StringIO()):
            capacity.run(os.path.join(d, 'out'), '18100', 'before', 24)
            self.table = capacity.read(os.path.join(d, 'out', 'table.md'))
        return made

    def test_each_size_is_read_twice_in_an_order_that_turns_back(self):
        self.assertEqual(self.measured({8: 240, 12: 200, 16: 180}), [(8, 1), (12, 1), (16, 1), (16, 2), (12, 2), (8, 2)])

    def test_a_reading_that_was_overlapped_is_made_again_and_is_not_what_the_others_are_judged_by(self):
        self.assertEqual(self.measured({8: 240, 12: 300}, overlapped=(0,)), [(8, 1), (8, 2), (12, 1), (12, 2), (8, 3)])
        self.assertIn('overlapped by rstest: not counted', self.table)

    def test_a_reading_is_made_again_no_more_than_the_attempts(self):
        self.assertEqual(self.measured({8: 240}, overlapped=(0, 1, 2))[:4], [(8, 1), (8, 2), (8, 3), (12, 1)])
        self.assertIn('8 copies not read: each of 3 readings was overlapped', self.table)

    def test_16_copies_are_not_read_where_12_were_no_faster_than_8(self):
        for seconds in ({8: 240, 12: 240}, {8: 240, 12: 300}, {8: 240}):
            with self.subTest(seconds): self.assertEqual(self.measured(seconds), [(8, 1), (12, 1), (12, 2), (8, 2)])

    def test_nothing_is_started_once_the_time_is_over_and_the_table_says_why(self):
        self.assertEqual(self.measured({8: 240}, limit=-60), [])
        self.assertIn('8 copies not read: the -1 minutes of the measurement were over', self.table)


class Turn(unittest.TestCase):
    def test_both_slots_are_held_while_the_readings_are_made_and_they_are_told_so(self):
        with tempfile.TemporaryDirectory() as d:
            lock = os.path.join(d, 'reading.lock')
            with mock.patch.object(reading_turn, 'SHARED_LOCK', lock), mock.patch.dict(os.environ, {'DEV_LOOP_HOME': os.path.join(d, 'home')}):
                with capacity.the_turn():
                    self.assertEqual(os.environ[reading_turn.TURN_HELD], str(os.getpid()))
                    self.assertTrue(reading_turn.turn_held(lock))
                    self.assertEqual(reading_turn.in_the_way(lock, os.path.join(d, 'home'), alone=True), [])
                    mine = subprocess.run([sys.executable, os.path.join(HERE, 'reading_turn.py'), 'mine', lock]).returncode
                self.assertNotIn(reading_turn.TURN_HELD, os.environ)
                self.assertFalse(reading_turn.is_held(lock))
            self.assertEqual(mine, 0)

    def test_a_process_that_holds_one_slot_or_none_has_no_turn(self):
        with tempfile.TemporaryDirectory() as d:
            lock = os.path.join(d, 'reading.lock'); second = reading_turn.second_of(lock)
            with open(lock, 'a') as first, open(second, 'a'), mock.patch.dict(os.environ, {reading_turn.TURN_HELD: str(os.getpid())}):
                fcntl.flock(first, fcntl.LOCK_EX)
                self.assertFalse(reading_turn.turn_held(lock))
                self.assertEqual(reading_turn.in_the_way(lock, os.path.join(d, 'home'), alone=True), [lock])
            for named in ('', '999999999', str(os.getpid())):
                with self.subTest(named), mock.patch.dict(os.environ, {reading_turn.TURN_HELD: named}):
                    self.assertFalse(reading_turn.turn_held(os.path.join(d, 'none.lock')))

    def test_a_replay_waits_for_a_measurement_as_for_a_full_pass(self):
        with tempfile.TemporaryDirectory() as d:
            lock = os.path.join(d, 'reading.lock')
            with mock.patch.object(reading_turn, 'SHARED_LOCK', lock), mock.patch.object(reading_turn, 'holder_pid', lambda _: os.getpid()), mock.patch.object(reading_turn, 'describe', lambda pid: 'it'):
                with mock.patch.object(reading_turn, 'read', lambda _: 'python3\0/x/capacity.py\0run\0'):
                    self.assertEqual(reading_turn.read_alone(), (os.getpid(), 'it'))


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

    def test_a_reading_whose_records_are_gone_or_that_left_no_count_is_told_nothing_of(self):
        with tempfile.TemporaryDirectory() as d:
            gone = os.path.join(d, 'gone')
            rows = capacity.table({'pages': 1, 'runs': [self.run_of(8, gone), self.run_of(8, gone, over=None)]}).splitlines()
        self.assertEqual([[cell.strip() for cell in row.split('|')[10:12]] for row in rows[2:4]], [['-', '0'], ['-', '-']])

    def test_with_one_8_copy_reading_nothing_is_told_against_it_that_it_is_itself(self):
        with tempfile.TemporaryDirectory() as d:
            text = capacity.table({'pages': 1, 'runs': [self.run_of(8, records(os.path.join(d, 'a'), ['x']))]})
        self.assertEqual(text.splitlines()[2].split('|')[10].strip(), '-')
        self.assertNotIn('against the two', text)


if __name__ == '__main__': unittest.main()
