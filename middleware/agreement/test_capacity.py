"""A11-1057: the measurement of 8, 12 and 16 copies (capacity.py). The readings are stand-ins: no browser is started."""
import contextlib, fcntl, io, json, os, shutil, signal, subprocess, sys, tempfile, time, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import quiet_monitoring  # noqa: E402,F401
import capacity      # noqa: E402
import reading_turn      # noqa: E402

GIB_KIB = 1024 * 1024
TICKS = os.sysconf('SC_CLK_TCK')


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f: f.write(text)


def one(at, busy=0.0, available=20, cpu=0.0, io_wait=0.0, **more):
    return {'at': at, 'busy': busy, 'own': more.pop('own', 0), 'availableKib': int(available * GIB_KIB), 'cpuWait': cpu, 'ioWait': io_wait, **more}


def process(proc, pid, parent, words, ticks=0, group='/run', ended=0, started=7):
    """A process of `ticks` of its own, whose ended children it waited for had `ended`."""
    write(os.path.join(proc, str(pid), 'stat'), f'{pid} (a b) S {parent} ' + '0 ' * 9 + f'{ticks} 0 {ended} 0 0 0 0 0 {started}\n')
    write(os.path.join(proc, str(pid), 'cmdline'), words.replace(' ', '\0') + '\0')
    write(os.path.join(proc, str(pid), 'cgroup'), f'0::{group}\n')


def group_used(cgroups, group, seconds): write(os.path.join(cgroups, group.lstrip('/'), 'cpu.stat'), f'usage_usec {int(seconds * 1e6)}\nuser_usec 1\n')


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
            read_ = capacity.sample(proc, (252, 0))
            no_drive = capacity.sample(proc, (1, 1))
        self.assertEqual({k: v for k, v in read_.items() if k != 'at'}, {'busy': 6.0, 'availableKib': 42, 'cpuWait': 2.5, 'ioWait': 0.5, 'ioFull': 0.25, 'load': 3.5, 'own': 0, 'writes': 40, 'writeMs': 500, 'writtenMib': 2.0, 'diskMs': 600})
        self.assertNotIn('writes', no_drive)

    def test_the_drive_figures_are_the_time_a_write_took_over_the_window_and_at_the_95th_percentile(self):
        window = [one(0, load=2, ioFull=0, writes=0, writeMs=0, writtenMib=0, diskMs=0), one(5, load=4, ioFull=1, writes=10, writeMs=50, writtenMib=10, diskMs=2500),
                  one(10, load=6, ioFull=2, writes=20, writeMs=2050, writtenMib=40, diskMs=5000), one(15, load=8, ioFull=3, writes=20, writeMs=2050, writtenMib=60, diskMs=7500)]
        self.assertEqual(capacity.drive_figures(window), {'load': 5.0, 'ioFull': 0.2, 'writeMs': 102.5, 'writeMs95': 200.0, 'writeMibS': 4.0, 'diskBusy': 0.5})
        self.assertEqual(capacity.drive_figures([one(0), one(5)]), {})
        self.assertNotIn('writeMs', capacity.drive_figures(window[2:]))

    def measurement(self, d):
        """The host under `d`: capacity.py is process 11 in /run, its reading in the group /run/pass and a copy in /run/copy."""
        proc, cgroups = os.path.join(d, 'proc'), os.path.join(d, 'cgroup')
        process(proc, 1, 0, '/sbin/init', ticks=9 * TICKS, group='/init')
        process(proc, 10, 1, 'zsh -c atomaut', ticks=9 * TICKS)
        process(proc, 11, 10, 'python3 capacity.py run', ticks=TICKS, ended=50 * TICKS)
        process(proc, 12, 11, 'sh /x/dev_loop.sh', ticks=2 * TICKS, ended=50 * TICKS)
        process(proc, 13, 12, 'pass_scope.py run', ticks=4 * TICKS, group='/run/pass')
        process(proc, 14, 13, 'chromium', ticks=4 * TICKS, group='/run/copy')
        process(proc, 20, 1, 'python3 -m unittest test_x', ticks=9 * TICKS, group='/theirs')
        for group, seconds in (('/run', 500), ('/run/pass', 8), ('/run/copy', 100), ('/theirs', 700), ('/init', 900)): group_used(cgroups, group, seconds)
        return proc, cgroups

    def test_the_measurements_own_processor_time_is_its_groups_totals_and_its_own_groups_processes_own_time(self):
        with tempfile.TemporaryDirectory() as d:
            proc, cgroups = self.measurement(d)
            self.assertEqual(capacity.OwnTime().seconds(proc, 11, cgroups), 8 + 100 + 1 + 2)

    def test_what_lost_its_parent_and_a_group_that_has_gone_are_still_the_measurements(self):
        with tempfile.TemporaryDirectory() as d:
            proc, cgroups = self.measurement(d)
            own = capacity.OwnTime()
            own.seconds(proc, 11, cgroups)
            shutil.rmtree(os.path.join(proc, '14')); shutil.rmtree(os.path.join(proc, '12'))
            process(proc, 15, 1, 'chromium --type=renderer', ticks=30 * TICKS, group='/run/copy')      # its browser ended: a tab is init's child
            group_used(cgroups, '/run/copy', 130)
            self.assertEqual(own.seconds(proc, 11, cgroups), 8 + 130 + 1 + 2)
            shutil.rmtree(os.path.join(cgroups, 'run', 'copy')); shutil.rmtree(os.path.join(proc, '15'))
            self.assertEqual(own.seconds(proc, 11, cgroups), 8 + 130 + 1 + 2)

    def test_a_group_under_a_counted_one_is_not_counted_again_and_a_reused_pid_is_another_process(self):
        with tempfile.TemporaryDirectory() as d:
            proc, cgroups = self.measurement(d)
            process(proc, 16, 13, 'node', ticks=TICKS, group='/run/pass/inner')
            group_used(cgroups, '/run/pass/inner', 5)
            own = capacity.OwnTime()
            self.assertEqual(own.seconds(proc, 11, cgroups), 8 + 100 + 1 + 2)
            process(proc, 12, 11, 'sh again', ticks=3 * TICKS, started=99)
            self.assertEqual(own.seconds(proc, 11, cgroups), 8 + 100 + 1 + 2 + 3)

    def test_the_others_are_what_the_processor_did_that_the_measurement_did_not(self):
        self.assertEqual(capacity.others_cores(one(0, busy=10, own=5), one(10, busy=70, own=45)), 2.0)
        self.assertEqual(capacity.others_cores(one(0, busy=0, own=0), one(10, busy=5, own=6)), 0)

    def test_quiet_is_the_others_at_one_and_a_half_cores_or_less_whatever_suites_run(self):
        for others, quiet in ((0, True), (1.5, True), (1.51, False)):
            with self.subTest(others): self.assertEqual((capacity.quiet({'others': others}), capacity.counted({'others': others, 'ended': None, 'seconds': 60})), (quiet, quiet))

    def test_the_host_is_waited_for_until_it_is_quiet_and_not_past_the_time(self):
        told = iter([({'others': 3.0}, None), ({'others': 1.0}, None)])
        with mock.patch.object(capacity, 'host_before', lambda: next(told)), contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(capacity.quiet_host(time.time() + 60), {'others': 1.0})
            self.assertIsNone(capacity.quiet_host(time.time() - 1))

    def test_a_host_that_turns_quiet_after_the_time_starts_nothing(self):
        clock = [0.0]

        def watched():
            clock[0] = 100.0
            return {'others': 0.0}, None

        with mock.patch.object(capacity, 'host_before', watched), mock.patch.object(capacity.time, 'time', lambda: clock[0]):
            self.assertIsNone(capacity.quiet_host(50))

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
                   one(100, busy=100, available=18, cpu=10, io_wait=1), one(105, busy=110, available=12, cpu=11, io_wait=1), one(110, busy=150, available=15, cpu=12, io_wait=3, own=40),
                   one(200, busy=900, available=1, cpu=99, io_wait=99)]      # the scoring after it
        self.assertEqual(capacity.host_figures(samples, 100, 110), {'cores': 5.0, 'cores95': 8.0, 'fallGib': 8.0, 'cpuWait': 0.2, 'ioWait': 0.2, 'own': 4.0, 'others': 1.0})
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

    def test_a_queue_s_copy_counts_its_largest_run_once_and_a_loop_that_took_over_adds_none(self):
        """A11-1150: copies.log has a line for each page's run. No more copies run at once than were asked."""
        log = os.path.join(self.folder(), 'copies.log')
        runs = [('1', 1024), ('1', 2048), ('2', 1024), ('2', 512), ('3', 256), (None, 1024)]      # `3` took over from a loop that died; the last is the repeat's
        write(log, ''.join(json.dumps({'kills': 0, 'peakMb': mb, 'limitMb': 2304, 'overLimit': [], **({'copy': copy} if copy else {})}) + '\n' for copy, mb in runs))
        self.assertEqual(capacity.copy_figures(log, 2), (4.0, []))

    def test_a_reading_has_its_time_its_copies_their_peaks_added_and_the_pages_over_the_limit(self):
        d = self.folder(); out, readings = self.read_pages(d)
        start = capacity.seconds_of('2026-12-27T10:00:00Z')
        with mock.patch.dict(os.environ, {'DEV_LOOP_HOME': d}):
            got = capacity.kept(out, 'n', [one(start - 600, available=4, own=3), one(start - 5, available=20), one(start, busy=0, available=19), one(start + 240, busy=480, available=12, own=240)])
            os.makedirs(f'{out}.unfinished'); os.rename(os.path.join(out, 'copies.log'), os.path.join(f'{out}.unfinished', 'copies.log'))      # ended while it was scored: `out` is there, empty
            unscored = capacity.kept(out, 'n', [one(start), one(start + 240)])
        self.assertEqual((got['seconds'], got['copies'], got['peaksGib'], got['over'], got['readings'], got['cores'], got['fallGib']), (240, 12, 1.5, ['a', 'b'], readings, 2.0, 8.0))
        self.assertEqual((unscored['seconds'], unscored['peaksGib']), (240, 1.5))
        self.assertEqual((got['ownSeconds'], got['own']), (237, 1.0))

    def test_a_reading_whose_pages_were_not_all_read_has_no_speed_and_no_figure_of_some_of_its_copies(self):
        d = self.folder(); out = os.path.join(d, 'out')
        write(os.path.join(f'{out}.unfinished', 'copies.log'), json.dumps({'kills': 0, 'peakMb': 2048, 'limitMb': 2304, 'overLimit': []}) + '\n')
        with mock.patch.dict(os.environ, {'DEV_LOOP_HOME': d}): got = capacity.kept(out, 'n', [one(0, available=20), one(5, available=3)])
        self.assertEqual((got['readings'], got.get('seconds'), got['peaksGib'], got['over'], got['fallGib'], got['ownSeconds']), (None, None, None, None, 17.0, 0))

    def test_pages_read_with_no_line_of_any_copy_have_no_count_of_pages_over_the_limit(self):
        self.assertEqual(capacity.copy_figures('/no/such/copies.log'), (None, None))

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
                         ['sh', os.path.join(HERE, 'dev_loop.sh'), '/o', '--only', '18100,18106', '--before', '/b', '--record', '--no-build', '--pass', 'n', '--wait', '300'])

    def test_a_reading_is_ended_with_what_it_started_when_memory_stays_short_or_the_time_is_over(self):
        for name, asked, why in (('memory', {'floor': 10 ** 6}, 'GB of memory available for'), ('time', {'limit': 2}, 'the time of the measurement was over')):
            with self.subTest(name):
                began = time.monotonic()
                d, got = self.read_with('echo "== 1 reading in 160"; sleep 30 & echo $! > "$1.child"; wait', **asked)
                self.assertLess(time.monotonic() - began, 20)
                self.assertIn(why, got['ended'])
                self.ended(os.path.join(d, '12-1.child'))

    def test_a_reading_that_waits_to_start_its_copies_is_ended_so_that_no_slot_is_held_and_is_not_counted(self):
        with mock.patch.object(capacity, 'START_SECONDS', 0.2):
            _, got = self.read_with('sleep 30')
            _, started = self.read_with('echo "== 1 reading in 160"; sleep 1')
        self.assertEqual((got['ended'], capacity.counted({**got, 'others': 0}), capacity.failed({**got, 'others': 0}), started['ended']), (capacity.NOT_STARTED, False, False, None))

    def test_a_reading_dev_loop_refused_for_memory_is_not_one_that_failed(self):
        _, refused = self.read_with('echo "dev_loop.sh: less than 4 GB is free beside the 8 GB left to the host" >&2; exit 1')
        _, broke = self.read_with('echo broke; exit 1')
        self.assertEqual((refused['ended'], capacity.failed({**refused, 'others': 0}), broke['ended'], capacity.failed({**broke, 'others': 0})), (capacity.NO_MEMORY, False, None, True))

    def test_a_unit_is_running_in_any_state_but_at_rest_and_none_is_where_none_was_named(self):
        self.assertFalse(capacity.spoiling())
        for state, running in (('activating', True), ('active', True), ('deactivating', True), ('inactive', False), ('failed', False)):
            told = subprocess.CompletedProcess([], 0, stdout=state + '\n')
            with self.subTest(state), mock.patch.object(capacity, 'SPOILED_BY', 'fstrim.service'), mock.patch.object(capacity.subprocess, 'run', lambda *args, **how: told):
                self.assertEqual(capacity.spoiling(), running)

    def test_a_reading_the_named_unit_ran_beside_is_ended_and_not_counted(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(capacity, 'SPOILED_BY', 'fstrim.service'), mock.patch.object(capacity, 'spoiling', lambda: True), mock.patch.object(capacity, 'SAMPLE_SECONDS', 0.05):
            _, ended, _ = capacity.watched(['sleep', '30'], dict(os.environ), os.path.join(folder, 'log'), time.time() + 60)
        self.assertEqual(ended, 'fstrim.service ran during it')
        self.assertFalse(capacity.counted({'others': 0, 'ended': ended, 'seconds': 60}))

    def test_the_groups_are_read_between_the_hosts_samples(self):
        looks = []
        with mock.patch.object(capacity, 'GROUP_SECONDS', 0.02), mock.patch.object(capacity.OWN, 'seconds', lambda *_: looks.append(1) or 0):
            self.read_with('sleep 1')
        samples = 1 + 1 / 0.05
        self.assertGreater(len(looks), 1.5 * samples)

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
            try:
                if ' Z ' in capacity.read(f'/proc/{pid}/stat'): return
            except (FileNotFoundError, ProcessLookupError): return
            time.sleep(0.05)
        self.fail('what the reading started is still running')

    def test_a_reading_is_named_apart_from_one_of_an_earlier_measurement_in_a_folder_of_the_same_name(self):
        d, _ = self.read_with('echo "$2"')
        with open(os.path.join(d, '12-1.log')) as f: self.assertRegex(f.read(), rf'^{os.path.basename(d)}-12-1-\d+\n$')

    def test_a_hangup_and_a_termination_end_the_script_so_that_its_reading_is_ended(self):
        with mock.patch.object(capacity, 'page_count', lambda *_: 48), mock.patch.object(capacity, 'run'):
            for number in (signal.SIGTERM, signal.SIGHUP):
                previous = signal.getsignal(number)
                self.addCleanup(signal.signal, number, previous)
                signal.signal(number, signal.SIG_DFL)
                capacity.main(self.ARGS)
                handler = signal.getsignal(number)
                signal.signal(number, previous)
                with self.subTest(number), self.assertRaises(SystemExit) as ended: handler(number, None)
                self.assertEqual(ended.exception.code, 128 + number)

    ARGS = ['run', 'out', '--only', '1', '--before', 'b', '--until', '2026-12-28T08:00:00Z']

    def test_pages_the_three_sizes_do_not_all_divide_are_not_measured(self):
        for pages in (0, 24, 32, 47):
            with self.subTest(pages), mock.patch.object(capacity, 'page_count', lambda *_: pages), mock.patch.object(capacity, 'run') as ran, self.assertRaises(SystemExit) as refused:
                capacity.main(self.ARGS)
            self.assertIn(f'{pages} pages do not divide evenly among 8, 12, 16 copies: give a multiple of 48', str(refused.exception))
            ran.assert_not_called()
        for pages in (48, 96):
            with self.subTest(pages), mock.patch.object(capacity, 'page_count', lambda *_: pages), mock.patch.object(capacity, 'run') as ran, mock.patch.object(capacity.signal, 'signal'):
                capacity.main(self.ARGS)
            self.assertEqual(ran.call_args.args[3:], (pages, capacity.seconds_of('2026-12-28T08:00:00Z')))

    def test_the_quiet_limit_is_the_callers_and_the_table_is_written_again_with_it(self):
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(capacity, 'QUIET_CORES', 1.5), mock.patch.object(capacity, 'page_count', lambda only, before: 48), contextlib.redirect_stdout(io.StringIO()):
            seen = []
            with mock.patch.object(capacity, 'run', lambda *args: seen.append(capacity.QUIET_CORES)):
                capacity.main(self.ARGS)
                capacity.main([*self.ARGS, '--quiet-cores', '3'])
            self.assertEqual(seen, [1.5, 3.0])
            with mock.patch.object(capacity, 'SPOILED_BY', None), mock.patch.object(capacity, 'run', lambda *args: seen.append(capacity.SPOILED_BY)):
                capacity.main([*self.ARGS, '--spoiled-by', 'fstrim.service'])
            self.assertEqual(seen[-1], 'fstrim.service')
            capacity.QUIET_CORES = 1.5
            with open(os.path.join(folder, 'runs.json'), 'w', encoding='utf-8') as f:
                json.dump({'pages': 48, 'quietCores': 3, 'runs': [{'size': 8, 'number': 1, 'ended': None, 'seconds': 60, 'others': 2.5, 'readings': None, 'over': []}]}, f)
            capacity.main(['table', folder])
            self.assertNotIn('no counted reading: 1 tried', capacity.read(os.path.join(folder, 'table.md')))

    def test_a_measurement_is_given_its_end(self):
        with self.assertRaises(SystemExit), contextlib.redirect_stderr(io.StringIO()): capacity.main(self.ARGS[:-2])


class Order(unittest.TestCase):
    START = 1000.0

    def setUp(self):
        made = tempfile.TemporaryDirectory(); self.addCleanup(made.cleanup)
        self.folder = os.path.join(made.name, 'out')

    def measured(self, others=(), ends=(), busy_slots=0, rooms=None, hours=10, pages=48, took=240):
        """`run` with a stand-in for the turn, the host, the board and each reading. `others` are the cores the others used in the readings in turn (0.4 after them), `ends` what each reading came to
        ('ok' after them, 'failed', or why it was ended), the first `busy_slots` looks find a slot held, and `rooms` are the MiB the board gives at each look (ample after them). `self.events` is what
        happened, in turn. Returns the sizes read."""
        made, self.events, self.starts, self.clock = [], [], [], getattr(self, 'clock', None) or [self.START]
        clock, held, others, ends, rooms = self.clock, [False] * busy_slots, list(others), list(ends), list(rooms or [])
        until = self.START + hours * 3600

        def reading(folder, size, number, only, before, deadline):
            made.append(size); self.starts.append(clock[0]); self.events.append(f'read {size}-{number}'); clock[0] += took
            how = ends.pop(0) if ends else 'ok'
            return {'size': size, 'number': number, 'status': 1 if how == 'failed' else 0, 'ended': None if how in ('ok', 'failed') else how, 'readings': None, 'over': [], 'peaksGib': None,
                    'seconds': took if how == 'ok' else None, 'others': others.pop(0) if others else 0.4}

        @contextlib.contextmanager
        def turn():
            taken = held.pop() if held else True
            self.events.append('taken' if taken else 'held by another')
            try: yield taken
            finally: self.events.append('given back')

        def waited(deadline):
            self.events.append('quiet wait')
            clock[0] += 30
            return {'load': 1} if clock[0] < deadline else None

        def room():
            self.events.append('board')
            return rooms.pop(0) if rooms else 10 ** 9

        def slept(seconds):
            self.events.append(f'sleep {seconds:.0f}'); clock[0] += seconds

        with mock.patch.object(capacity, 'one_reading', reading), mock.patch.object(capacity, 'the_turn', turn), mock.patch.object(capacity, 'quiet_host', waited), mock.patch.object(capacity, 'board_room', room), \
                mock.patch.object(capacity.time, 'time', lambda: clock[0]), mock.patch.object(capacity.time, 'sleep', slept), contextlib.redirect_stdout(io.StringIO()):
            capacity.run(self.folder, '18100', 'before', pages, until)
        self.table = capacity.read(os.path.join(self.folder, 'table.md'))
        return made

    def test_the_odd_size_is_read_again_until_the_sizes_were_read_beside_much_the_same(self):
        self.assertEqual(self.measured(others=[0.2, 0.3, 1.4, 0.9, 0.3, 0.2, 0.2]), [8, 12, 16, 16, 12, 8], 'a reading of each size within a core of the others is enough')
        self.folder += '-apart'
        with mock.patch.object(capacity, 'QUIET_CORES', 3):
            self.assertEqual(self.measured(others=[0.2, 0.4, 2.0, 2.2, 0.3, 0.5, 1.3]), [8, 12, 16, 16, 12, 8, 16])

    def test_a_difference_of_a_whole_core_is_too_much(self):
        self.assertEqual(self.measured(others=[0.0, 0.0, 1.0, 1.0, 0.0, 0.0, 0.5]), [8, 12, 16, 16, 12, 8, 16])

    def test_nothing_is_started_while_the_named_unit_runs(self):
        looks = iter([True, True])
        with mock.patch.object(capacity, 'spoiling', lambda: next(looks, False)):
            self.assertEqual(self.measured()[:1], [8])
        self.assertEqual(self.events[:6], ['quiet wait', 'sleep 60', 'quiet wait', 'sleep 60', 'quiet wait', 'board'])

    def test_each_size_is_read_once_first_and_the_second_round_turns_back(self):
        self.assertEqual(self.measured(), [8, 12, 16, 16, 12, 8])

    def test_the_second_round_waits_for_the_first_to_be_whole(self):
        self.assertEqual(self.measured(others=[0.4, 3.0, 0.4, 3.0]), [8, 12, 12, 16, 16, 16, 12, 8])

    def test_16_copies_are_read_where_12_were_no_faster_than_8(self):
        self.assertEqual(self.measured(), [8, 12, 16, 16, 12, 8])      # every reading takes the same time

    def test_readings_the_others_spoiled_use_up_no_attempt(self):
        self.assertEqual(self.measured(others=[3.0] * 7)[:9], [8] * 8 + [12])
        self.assertIn('8 copies: 7 reading(s) not counted, in which the others used 3.0, 3.0, 3.0, 3.0, 3.0, 3.0, 3.0 cores', self.table.splitlines())
        self.assertNotIn('given up', self.table)

    def test_after_a_reading_that_does_not_count_nothing_is_held_for_five_minutes(self):
        self.measured(others=[3.0])
        self.assertEqual(self.events[:8], ['quiet wait', 'board', 'taken', 'read 8-1', 'given back', 'sleep 300', 'quiet wait', 'board'])
        self.assertEqual(self.events.count('sleep 300'), 1)

    def test_it_ends_at_the_time_and_starts_nothing_after_it(self):
        self.assertEqual(self.measured(others=[3.0] * 99, hours=1), [8] * 7)      # each takes 30 s of quiet, 240 s of reading and 300 s of pause
        self.assertLess(max(self.starts), self.START + 3600)
        self.assertIn('| 16 | - | - | - | - | - | - | - | - | - | - | - | - | no counted reading: 0 tried |', self.table.splitlines())
        self.assertIn('| no counted reading: 7 tried, in which the others used 3.0, 3.0, 3.0, 3.0, 3.0, 3.0, 3.0 cores |', self.table)

    def test_the_end_is_not_slept_past(self):
        self.measured(others=[3.0] * 99, hours=0.1)
        self.assertEqual([event for event in self.events if event.startswith('sleep')], ['sleep 90'])

    def test_a_size_the_board_has_no_memory_for_is_passed_over_and_no_slot_is_taken_for_it(self):
        twelve, sixteen = reading_turn.PEAKS_MIB[12], reading_turn.PEAKS_MIB[16]
        self.assertEqual(self.measured(rooms=[sixteen, twelve - 1, 0, twelve - 1, sixteen]), [8, 12, 16, 16, 12, 8])
        self.assertEqual(self.events[:9], ['quiet wait', 'board', 'taken', 'read 8-1', 'given back', 'quiet wait', 'board', 'sleep 60', 'quiet wait'])
        self.assertEqual(self.events[9:12], ['board', 'sleep 60', 'quiet wait'])

    def test_with_room_for_8_alone_the_sizes_after_it_wait_and_12_goes_before_16(self):
        twelve = reading_turn.PEAKS_MIB[12]
        self.assertEqual(self.measured(rooms=[10 ** 9, 10 ** 9, twelve, twelve])[:4], [8, 12, 16, 16])
        self.folder += '-again'; del self.clock
        self.assertEqual(self.measured(rooms=[reading_turn.PEAKS_MIB[8], twelve - 1, twelve])[:3], [8, 12, 16])

    def test_the_host_is_waited_for_with_nothing_held_and_each_reading_has_a_turn_of_its_own(self):
        self.measured(busy_slots=1)
        self.assertEqual(self.events[:11], ['quiet wait', 'board', 'held by another', 'given back', 'sleep 5', 'quiet wait', 'board', 'taken', 'read 8-1', 'given back', 'quiet wait'])

    def test_a_size_that_fails_three_times_on_a_quiet_host_is_given_up_and_named(self):
        self.assertEqual(self.measured(ends=['failed'] * 3), [8, 8, 8, 12, 16, 16, 12])
        self.assertIn('8 copies: 3 reading(s) not counted, in which the others used 0.4, 0.4, 0.4 cores; given up after 3 that failed on a quiet host', self.table.splitlines())

    def test_a_failure_while_the_others_were_loud_or_an_ending_of_ours_is_not_one_of_the_three(self):
        for name, more in (('loud', {'others': [3.0] * 3, 'ends': ['failed'] * 3}), ('not started', {'ends': [capacity.NOT_STARTED] * 3})):
            with self.subTest(name):
                self.folder += name; self.clock = [self.START]
                self.assertEqual(self.measured(**more)[:4], [8, 8, 8, 8])

    def test_a_reading_ended_for_memory_is_that_sizes_answer(self):
        short = f'under 4 GB {capacity.MEMORY_SHORT} 15 s'
        self.assertEqual(self.measured(ends=['ok', short]), [8, 12, 16, 16, 12, 8])
        self.assertIn(f'| {short} |', self.table)
        self.assertIn('12 copies: 0 reading(s) not counted', self.table.splitlines())

    def test_a_reading_ended_for_memory_while_the_others_were_loud_is_read_again(self):
        self.assertEqual(self.measured(others=[3.0], ends=[f'under 4 GB {capacity.MEMORY_SHORT} 15 s'])[:2], [8, 8])

    def test_a_reading_ended_because_the_time_was_over_is_not_counted(self):
        self.measured(ends=['ok', capacity.TIME_OVER], hours=0.2)
        self.assertIn('12 copies: 1 reading(s) not counted, in which the others used 0.4 cores', self.table.splitlines())

    def test_a_run_that_was_stopped_goes_on_from_what_it_kept(self):
        self.assertEqual(self.measured(hours=0.15), [8, 12])
        write(os.path.join(self.folder, '16-1.log'), 'stopped part way')
        self.assertEqual(self.measured(), [16, 16, 12, 8])
        self.assertEqual([event for event in self.events if event.startswith('read')], ['read 16-2', 'read 16-3', 'read 12-2', 'read 8-2'])
        self.assertEqual(len(capacity.load(os.path.join(self.folder, 'runs.json'))['runs']), 6)

    def test_a_reading_not_made_because_the_time_ran_out_is_not_said_again(self):
        @contextlib.contextmanager
        def late():
            self.clock[0] += 10 ** 6
            yield True

        self.measured(others=[3.0], hours=0.15)
        said, end = io.StringIO(), self.clock[0] + 60
        with mock.patch.object(capacity, 'quiet_host', lambda until: {} if self.clock[0] < until else None), mock.patch.object(capacity, 'board_room', lambda: 10 ** 9), mock.patch.object(capacity, 'the_turn', late), \
                mock.patch.object(capacity.time, 'time', lambda: self.clock[0]), contextlib.redirect_stdout(said):
            capacity.run(self.folder, '18100', 'before', 48, end)
        self.assertNotIn('not counted:', said.getvalue())

    def test_readings_of_other_pages_are_not_gone_on_with(self):
        self.measured(hours=0.15)
        with self.assertRaises(SystemExit) as refused: self.measured(pages=96)
        self.assertIn('holds readings of 48 pages, not of 96', str(refused.exception))

    def test_the_table_is_written_after_every_reading(self):
        written, write_table = [], capacity.write_table

        def noted(folder):
            written.append(sum(event.startswith('read') for event in self.events))
            write_table(folder)

        with mock.patch.object(capacity, 'write_table', noted): self.measured()
        self.assertEqual(written, [0, 1, 2, 3, 4, 5, 6])


class Board(unittest.TestCase):
    def room(self, printed, status=0, available=20):
        def ran(command, **more):
            self.assertEqual(command, ['atomaut', 'budget', '--json'])
            if status: raise subprocess.CalledProcessError(status, command)
            return subprocess.CompletedProcess(command, 0, printed, '')

        with mock.patch.object(capacity.subprocess, 'run', ran), mock.patch.object(capacity, 'available_kib', lambda _: int(available * GIB_KIB)), contextlib.redirect_stdout(io.StringIO()):
            return capacity.board_room()

    def test_the_room_is_what_a_calm_board_gives_in_mib_and_nothing_otherwise(self):
        calm = {'state': 'calm', 'memoryBytes': 3 * 1024 ** 2, 'jobs': 3}
        self.assertEqual(self.room(json.dumps(calm)), 3)
        self.assertEqual(self.room(json.dumps({**calm, 'state': 'pressure'})), 0)
        self.assertEqual(self.room(json.dumps({**calm, 'jobs': 2})), 0)
        self.assertEqual((self.room(json.dumps(calm), available=11.9), self.room(json.dumps(calm), available=12)), (0, 3))
        self.assertEqual((self.room('not json'), self.room('{}'), self.room('', status=1)), (0, 0, 0))


class Turn(unittest.TestCase):
    def test_both_slots_are_held_for_a_reading_and_it_is_told_so(self):
        with tempfile.TemporaryDirectory() as d:
            lock = os.path.join(d, 'reading.lock')
            with mock.patch.object(reading_turn, 'SHARED_LOCK', lock), mock.patch.dict(os.environ, {'DEV_LOOP_HOME': os.path.join(d, 'home')}):
                with capacity.the_turn() as taken:
                    self.assertTrue(taken)
                    self.assertEqual(os.environ[reading_turn.TURN_HELD], str(os.getpid()))
                    self.assertTrue(reading_turn.turn_held(lock))
                    self.assertEqual(reading_turn.in_the_way(lock, os.path.join(d, 'home'), alone=True), [])
                    mine = subprocess.run([sys.executable, os.path.join(HERE, 'reading_turn.py'), 'mine', lock]).returncode
                self.assertNotIn(reading_turn.TURN_HELD, os.environ)
                self.assertFalse(reading_turn.is_held(lock))
            self.assertEqual(mine, 0)

    def test_where_another_reading_holds_a_slot_no_turn_is_taken_and_nothing_is_held(self):
        with tempfile.TemporaryDirectory() as d:
            lock = os.path.join(d, 'reading.lock'); second = reading_turn.second_of(lock)
            with open(second, 'a') as theirs, mock.patch.object(reading_turn, 'SHARED_LOCK', lock), mock.patch.dict(os.environ, {}):
                fcntl.flock(theirs, fcntl.LOCK_EX)
                with capacity.the_turn() as taken:
                    self.assertFalse(taken)
                    self.assertFalse(reading_turn.is_held(lock))
                    self.assertNotIn(reading_turn.TURN_HELD, os.environ)

    def test_no_turn_is_taken_while_a_reading_stands_in_line(self):
        """A11-1170"""
        with tempfile.TemporaryDirectory() as d:
            lock = os.path.join(d, 'reading.lock')
            with mock.patch.object(reading_turn, 'SHARED_LOCK', lock), mock.patch.dict(os.environ, {}):
                with reading_turn.place_in_line(lock, d, False):
                    with capacity.the_turn() as taken:
                        self.assertFalse(taken)
                        self.assertFalse(reading_turn.is_held(lock))
                with capacity.the_turn() as taken: self.assertTrue(taken)

    def test_a_reading_inside_the_turn_is_not_held_up_by_the_line(self):
        """A11-1170: one that came after the turn was taken stands in line, and waits for it to end."""
        with tempfile.TemporaryDirectory() as d:
            lock = os.path.join(d, 'reading.lock')
            start = [sys.executable, os.path.join(HERE, 'reading_turn.py'), 'start', lock, '--home', os.path.join(d, 'home'), '--wait', '0', '--min-copies', '2', '--copy-mib', '2304', '--copy-uses-mib', '1037',
                     '--copy-cores-percent', '120', '--', 'true']
            path = os.pathsep.join(p for p in os.environ['PATH'].split(os.pathsep) if not os.path.exists(os.path.join(p, 'atomaut')))
            clean = {k: v for k, v in os.environ.items() if k not in reading_turn.IN_A_LEASE}
            with mock.patch.object(reading_turn, 'SHARED_LOCK', lock), mock.patch.dict(os.environ, {}):
                with capacity.the_turn() as taken:
                    self.assertTrue(taken)
                    with reading_turn.place_in_line(lock, d, False) as other:
                        self.assertIsNone(other)      # this process holds the turn
                    with mock.patch.dict(os.environ, {reading_turn.TURN_HELD: ''}), reading_turn.place_in_line(lock, d, False):
                        inside = {**clean, 'PATH': path, 'HOME': d, reading_turn.TURN_HELD: str(os.getpid())}
                        done = subprocess.run(start, env=inside, capture_output=True, text=True, timeout=60)
            self.assertEqual(done.returncode, 0, done.stderr)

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
        return {'size': size, 'status': 0, 'ended': None, 'readings': readings, 'over': [], 'peaksGib': 9.0, 'seconds': seconds, 'cores': 6.6, 'cores95': 11.7, 'fallGib': 7.1, 'cpuWait': 0.25, 'ioWait': 0.04, 'others': 0.4, 'own': 6.2, **more}

    def test_a_row_for_each_counted_reading_and_the_speech_against_the_8_copy_readings(self):
        with tempfile.TemporaryDirectory() as d:
            same = [records(os.path.join(d, f'same-{n}'), ['link, home']) for n in range(3)]
            other = [records(os.path.join(d, f'other-{n}'), ['link, away']) for n in range(2)]
            text = capacity.table({'pages': 1, 'runs': [self.run_of(8, same[0]), self.run_of(12, other[0], seconds=200), self.run_of(16, None, over=['x'], status=1, seconds=None),
                                                       self.run_of(16, same[2], over=['x'], ended='under 4 GB of memory available for 15 s'), self.run_of(12, other[1]), self.run_of(8, same[1]),
                                                       self.run_of(12, same[2], others=2.5)]})
        lines = text.splitlines()
        self.assertEqual(lines[0].split('|')[6].strip(), 'cores of the measurement')
        self.assertEqual(lines[2], '| 8 | 15 | 4.0 | 6.6 | 11.7 | 6.2 | 0.4 | 7.1 | 9.0 | 25% | 4% | 0 | 0 |  |')
        self.assertEqual(lines[3], '| 12 | 18 | 3.3 | 6.6 | 11.7 | 6.2 | 0.4 | 7.1 | 9.0 | 25% | 4% | 1 | 0 |  |')
        self.assertEqual(lines[4], '| 16 | 15 | 4.0 | 6.6 | 11.7 | 6.2 | 0.4 | 7.1 | 9.0 | 25% | 4% | 0 | 1 | under 4 GB of memory available for 15 s |')
        self.assertEqual(lines[7], '')
        self.assertIn('12 copies: 1 reading(s) not counted, in which the others used 2.5 cores', lines)
        self.assertIn('16 copies: 1 reading(s) not counted, in which the others used 0.4 cores', lines)
        self.assertIn('12 copies against the two 8-copy readings, 2 reading(s), 1 pages: 0 same, 0 unsteady, 1 differs, 0 missing', lines)
        self.assertIn('16 copies against the two 8-copy readings, 1 reading(s), 1 pages: 1 same, 0 unsteady, 0 differs, 0 missing', lines)
        self.assertEqual(sum(line.startswith('| 12 |') for line in lines), 4)      # two readings, and their two rows of the host

    def test_the_8_copy_readings_are_told_against_each_other_and_a_page_unlike_one_of_them_only_is_not_counted(self):
        with tempfile.TemporaryDirectory() as d:
            first, second = records(os.path.join(d, 'a'), ['link, home']), records(os.path.join(d, 'b'), ['link, away'])
            sized = records(os.path.join(d, 'c'), ['link, away'])
            rows = capacity.table({'pages': 1, 'runs': [self.run_of(8, first), self.run_of(12, sized), self.run_of(8, second)]}).splitlines()
        self.assertEqual([row.split('|')[12].strip() for row in rows[2:5]], ['1', '0', '1'])

    def test_a_reading_whose_records_are_gone_or_that_left_no_count_is_told_nothing_of(self):
        with tempfile.TemporaryDirectory() as d:
            gone = os.path.join(d, 'gone')
            rows = capacity.table({'pages': 1, 'runs': [self.run_of(8, gone), self.run_of(8, gone, over=None)]}).splitlines()
        self.assertEqual([[cell.strip() for cell in row.split('|')[12:14]] for row in rows[2:4]], [['-', '0'], ['-', '-']])

    def test_with_one_8_copy_reading_nothing_is_told_against_it_that_it_is_itself(self):
        with tempfile.TemporaryDirectory() as d:
            text = capacity.table({'pages': 1, 'runs': [self.run_of(8, records(os.path.join(d, 'a'), ['x']))]})
        self.assertEqual(text.splitlines()[2].split('|')[12].strip(), '-')
        self.assertNotIn('against the two', text)


if __name__ == '__main__': unittest.main()
