"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_tidy_passes.py'   (from the repository root)"""
import contextlib, fcntl, io, json, os, shutil, subprocess, sys, tempfile, time, unittest, unittest.mock
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import dev_loop as dl
import replay_pass
import test_dev_loop as loop_tests      # its stand-ins for a whole pass; imported as a module, so that its tests do not run twice
import tidy_passes as tp

DEV_LOOP = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dev_loop.py')
BUILD = loop_tests.A
OLD = 10      # days: past the 3 that keep a pass
READING_GOES = (f'{BUILD}/batches/pages-000/recording-1.jsonl.gz', f'{BUILD}/report.json', 'recordings.json', 'sweep-plans.json', 'replay.log')
READING_STAYS = (f'{BUILD}/run.json', f'{BUILD}/times.json')
OUT_GOES = ('work/held-out/x.json', 'replay-work/pages.json', 'replayed/r.json', 'units/index.html', 'only/before/work/w.json', 'build.log', 'runtime-1.log')
OUT_STAYS = ('dev-figure.json', 'dev-figure.txt', 'dev-pages.json', 'scored/round/misses.json', 'only/before/scored/s.json', 'only-pages.txt', 'run.json', 'times.json')


# the rounds' host records are not where these run, in CI or under a made-up HOME (A11-961): every reader, the scripts run here included, takes the committed records
COMMITTED = unittest.mock.patch.dict(os.environ, {'AE_COMMITTED_RECORDS_ONLY': '1'})


def setUpModule(): COMMITTED.start()


def tearDownModule(): COMMITTED.stop()


def write(path, text='x'):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w') as f: f.write(text)


def tree(top):
    """{path: content, or where a link points}: everything under `top`."""
    found = {}
    for folder, folders, files in os.walk(top):
        for name in folders + files:
            path = os.path.join(folder, name); key = os.path.relpath(path, top)
            if os.path.islink(path): found[key] = ('link', os.readlink(path))
            elif os.path.isdir(path): found[key] = 'folder'
            else:
                with open(path, 'rb') as f: found[key] = f.read()
    return found


def age(path, days):
    """Sets every file under `path` (or `path`) as last modified `days` ago."""
    when = time.time() - days * tp.DAY
    for folder, folders, files in os.walk(path, topdown=False):
        for name in files + folders: os.utime(os.path.join(folder, name), (when, when), follow_symlinks=False)
    os.utime(path, (when, when))


class Home(unittest.TestCase):
    """A loop home in a temporary folder, which is HOME too, so that the host's lock and last full pass are never read."""
    def setUp(self):
        self.d = os.path.realpath(tempfile.mkdtemp()); self.addCleanup(shutil.rmtree, self.d)
        self.home = os.path.join(self.d, 'home'); os.makedirs(os.path.join(self.home, 'readings'))
        patch = mock.patch.dict(os.environ, {'HOME': self.d, 'DEV_LOOP_HOME': self.home}); patch.start(); self.addCleanup(patch.stop)

    def at(self, *path): return os.path.join(self.home, *path)

    def a_reading(self, number, days=OLD):
        folder = self.at('readings', f'pass-{number}')
        for name in READING_GOES + READING_STAYS: write(os.path.join(folder, name), name)
        age(folder, days)
        return folder

    def a_pass(self, number, days=OLD, figure=True, out=None, **told):
        """A reading and the out folder that names it; a full pass unless told otherwise."""
        reading = self.a_reading(number, days)
        out = out or self.at('out', f'pass-{number}')
        for name in OUT_GOES + OUT_STAYS:
            if figure or name != 'dev-figure.json': write(os.path.join(out, name), name)
        write(os.path.join(out, 'pass.json'), json.dumps({'pass': str(number), 'readings': reading, 'scoreOnly': False, **told}))
        age(out, days)
        return reading, out

    def tidied(self, number): return not os.path.exists(self.at('readings', f'pass-{number}', 'recordings.json'))

    def tidy(self, *flags):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err): status = dl.main(['tidy', *flags])
        return status, out.getvalue(), err.getvalue()

    def applied(self):
        status, out, err = self.tidy('--apply')
        self.assertEqual(status, 0, err)
        return out

    def kept_line(self, out, name): return next((line for line in out.splitlines() if line.startswith(f'keep    {name}  ')), None)

    def assert_kept_for(self, number, reason):
        """The pass `number` stays whole for `reason` alone, while an otherwise equal older pass is tidied."""
        self.a_reading('equal', OLD + 1)
        before = tree(self.at('readings', f'pass-{number}'))
        line = self.kept_line(self.applied(), f'readings/pass-{number}')
        self.assertIsNotNone(line)
        self.assertEqual(line.rsplit('  ', 1)[1], reason)
        self.assertEqual(tree(self.at('readings', f'pass-{number}')), before)
        self.assertTrue(self.tidied('equal'))


class KeepReasons(Home):
    def test_the_last_full_pass_and_the_one_before_it_are_kept_and_an_older_full_pass_is_not(self):
        for number, days in ((1, 12), (2, 11), (3, 10)): self.a_pass(number, days)
        out = self.applied()
        self.assertTrue(self.kept_line(out, 'readings/pass-3').endswith('  the last full pass'))
        self.assertTrue(self.kept_line(out, 'readings/pass-2').endswith('  the full pass before it'))
        self.assertEqual([self.tidied(n) for n in (1, 2, 3)], [True, False, False])

    def test_an_only_run_a_replay_a_score_only_run_and_a_pass_with_no_figure_are_no_full_pass(self):
        self.a_pass(1, 20); self.a_pass(2, 19)
        self.a_pass(3, only='18527'); self.a_pass(4, replay=True); self.a_pass(5, scoreOnly=True); self.a_pass(6, figure=False)
        self.applied()
        self.assertEqual([self.tidied(n) for n in (1, 2, 3, 4, 5, 6)], [False, False, True, True, True, True])

    def test_the_pass_recordings_current_points_at_is_kept(self):
        self.a_reading(1)
        os.makedirs(self.at('recordings')); os.symlink(self.at('readings', 'pass-1'), self.at('recordings', 'current'))
        self.assert_kept_for(1, 'recordings/current points at it')

    def name_as_last_full(self, out): write(os.path.join(self.d, '.local', 'share', 'a11ign', 'dev-loop-last-full.json'), json.dumps({'out': out}))

    def test_the_pass_whose_out_folder_is_named_as_the_last_full_one_is_kept(self):
        _, out = self.a_pass(1, only='18527')
        self.name_as_last_full(out)
        self.assert_kept_for(1, 'named in dev-loop-last-full.json')

    def test_a_reading_that_the_last_full_pass_of_another_home_reads_or_records_from_is_kept(self):
        for key in ('readings', 'recordings'):
            with self.subTest(key):
                reading = self.a_reading(key)
                other = os.path.join(self.d, f'other-{key}'); write(os.path.join(other, 'pass.json'), json.dumps({key: reading}))
                self.name_as_last_full(other)
                self.assert_kept_for(key, 'named in dev-loop-last-full.json')
                shutil.rmtree(reading)

    def test_a_pass_with_a_keep_file_is_kept_and_its_first_line_is_the_reason_shown(self):
        _, out = self.a_pass(1, only='18527')
        write(os.path.join(out, 'keep'), 'BEFORE of A11-999\nand more\n'); age(out, OLD)
        self.assert_kept_for(1, 'marked to keep: BEFORE of A11-999')

    def test_an_empty_keep_file_in_the_reading_keeps_it(self):
        write(os.path.join(self.a_reading(1), 'keep'), ''); age(self.at('readings', 'pass-1'), OLD)
        self.assert_kept_for(1, 'marked to keep')

    def test_a_pass_that_ended_less_than_3_days_ago_is_kept(self):
        self.a_reading(1, days=2.9)
        self.assert_kept_for(1, 'ended less than 3 days ago')

    def test_one_that_ended_over_3_days_ago_is_not(self):
        self.a_reading(1, days=3.1)
        self.applied()
        self.assertTrue(self.tidied(1))

    def test_scoring_a_pass_again_keeps_it_3_more_days(self):
        _, out = self.a_pass(1, figure=False)
        os.utime(os.path.join(out, 'pass.json'))
        self.assert_kept_for(1, 'ended less than 3 days ago')


class InUse(Home):
    def child(self, *command, **how):
        """A process that waits on its stdin, so that it ends when told."""
        process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE, **how)
        self.addCleanup(self.end, process)
        process.stdout.readline()      # it is up, and holds what it is to hold
        return process

    def end(self, process):
        if process.poll() is None: process.communicate(timeout=30)

    def waiting(self, *args, code='', **how): return self.child(sys.executable, '-c', f'import sys; {code}print(flush=True); sys.stdin.read()', *args, **how)

    def assert_in_use_then_not(self, process):
        self.a_reading('equal', OLD + 1)
        line = self.kept_line(self.applied(), 'readings/pass-1')
        self.assertIn(f'in use by process {process.pid} (', line)
        self.assertFalse(self.tidied(1)); self.assertTrue(self.tidied('equal'))
        self.end(process)
        self.applied()
        self.assertTrue(self.tidied(1))

    def test_a_process_with_a_file_of_the_reading_open(self):
        reading = self.a_reading(1)
        self.assert_in_use_then_not(self.waiting(code=f'f = open({os.path.join(reading, "recordings.json")!r}); '))

    def test_a_process_whose_working_folder_is_in_the_reading(self):
        self.assert_in_use_then_not(self.waiting(cwd=os.path.join(self.a_reading(1), BUILD)))

    def test_a_process_given_the_out_folder_as_an_argument_relative_to_where_it_runs(self):
        self.a_pass(1, only='18527')
        self.assert_in_use_then_not(self.waiting('pass-1', cwd=self.at('out')))

    def test_a_replay_that_has_opened_nothing_yet_is_in_the_pass_it_names_by_number(self):
        self.a_reading(1)
        script = os.path.join(self.d, 'replay_pass.sh'); write(script, 'echo; read line\n')
        self.assert_in_use_then_not(self.child('sh', script, os.path.join(self.d, 'replay-out'), '--pass', '1'))

    def test_a_process_that_enters_a_pass_after_the_list_was_made_is_seen_before_it_is_removed(self):
        self.a_reading(1)
        late = [tp.Process(7, 'replay', [], ['1'])]
        with mock.patch.object(tp, 'processes', side_effect=[[], late]): out = self.applied()
        self.assertIn('left    readings/pass-1  in use by process 7 (replay)', out)
        self.assertFalse(self.tidied(1))
        self.assertIn('from 0 passes', out)

    def test_a_run_given_an_out_folder_of_another_home_is_in_the_reading_it_names(self):
        other = os.path.join(self.d, 'other-out'); write(os.path.join(other, 'pass.json'), json.dumps({'readings': self.a_reading(1)}))
        self.assert_in_use_then_not(self.waiting('--before', other))

    def test_a_keep_file_written_after_the_list_was_made_is_seen_before_the_pass_is_removed(self):
        reading = self.a_reading(1)
        listing = tp.listing
        def and_then_marked(plan): write(os.path.join(reading, 'keep'), 'late'); return listing(plan)
        with mock.patch.object(tp, 'listing', and_then_marked): out = self.applied()
        self.assertIn('left    readings/pass-1  marked to keep: late', out)
        self.assertFalse(self.tidied(1))

    def test_apply_by_hand_removes_nothing_while_a_reading_holds_the_lock(self):
        self.a_reading(1)
        lock = os.path.join(self.d, '.local', 'share', 'a11ign', 'dev-loop-reading.lock'); write(lock, '')
        before = tree(self.home)
        with open(lock) as held:
            fcntl.flock(held, fcntl.LOCK_EX)
            status, _, err = self.tidy('--apply')
        self.assertEqual((status, err), (2, 'dev_loop.py tidy: a reading is running\n'))
        self.assertEqual(tree(self.home), before)


class NothingElse(Home):
    def test_apply_removes_the_listed_names_of_old_passes_and_nothing_else(self):
        reading, out = self.a_pass(1, only='18527')
        _, beside = self.a_pass(2, only='18527', out=self.at('out-a1'))
        outside = os.path.join(self.d, 'outside'); write(os.path.join(outside, 'precious'), 'precious')
        for path in ('readings/macos-0/report.json', 'readings/macos-0/recordings.json', 'frozen/work/a', 'snap/pass.json', 'cache/build.log', 'projects/work/a', 'bundle/b.xz', 'loose.log', 'run.pid',
                     'out/loose.log', 'out/no-pass/work/a', 'readings/pass-1/unknown/report.json', 'readings/pass-1/unknown.txt', 'out/pass-1/unknown/a'):
            write(self.at(path), path)
        os.symlink(outside, self.at('readings', 'pass-9'))      # a linked pass folder
        os.symlink(outside, self.at('out', 'linked-out'))
        os.symlink(os.path.join(outside, 'precious'), os.path.join(reading, BUILD, 'batches', 'link'))      # inside what goes: the link goes, its file stays
        os.symlink(os.path.join(outside, 'precious'), os.path.join(out, 'linked.log'))
        os.symlink(outside, os.path.join(beside, 'only', 'after'))      # only/after/work would be outside the pass
        write(os.path.join(outside, 'work', 'a'))
        elsewhere = os.path.join(self.d, 'other-home', 'readings', 'pass-1'); write(os.path.join(elsewhere, 'recordings.json'))
        write(self.at('out', 'of-another', 'pass.json'), json.dumps({'readings': elsewhere}))
        write(self.at('out', 'of-another', 'work', 'a'))
        write(self.at('out', 'unreadable', 'pass.json'), 'not json'); write(self.at('out', 'unreadable', 'work', 'a'))
        age(self.home, OLD)
        before, outside_before = tree(self.home), tree(outside)
        self.applied()
        gone = [f'readings/pass-{n}/{name}' for n in (1, 2) for name in (f'{BUILD}/batches', f'{BUILD}/report.json', 'recordings.json', 'sweep-plans.json', 'replay.log')]
        gone += [f'{folder}/{name}' for folder in ('out/pass-1', 'out-a1') for name in ('work', 'replay-work', 'replayed', 'units', 'only/before/work', 'build.log', 'runtime-1.log')]
        expected = {path: value for path, value in before.items() if not any(path == g or path.startswith(g + '/') for g in gone)}
        after = tree(self.home); del after[tp.TIDIED]
        self.assertEqual(after, expected)
        self.assertEqual(tree(outside), outside_before)

    def test_a_home_of_saved_pages_or_without_readings_is_refused_and_unchanged(self):
        self.a_reading(1)
        for name, make, unmake in (('serve.json', lambda: write(self.at('serve.json'), '{}'), lambda: os.remove(self.at('serve.json'))),
                                   ('snapshots', lambda: os.makedirs(self.at('snapshots')), lambda: os.rmdir(self.at('snapshots'))),
                                   ('readings', lambda: os.rename(self.at('readings'), self.at('kept')), lambda: os.rename(self.at('kept'), self.at('readings')))):
            with self.subTest(name):
                make(); before = tree(self.home)
                for flags in ((), ('--apply',), ('--after-pass',)):
                    status, out, err = self.tidy(*flags)
                    self.assertEqual((status, out, err.count('\n')), (2, '', 1))
                    self.assertIn(name, err)
                self.assertEqual(tree(self.home), before)
                unmake()

    def test_a_dry_run_changes_nothing_and_says_the_sizes_the_reasons_and_the_total(self):
        self.a_reading(1); self.a_reading(2, days=1)
        write(self.at('readings', 'macos-0', 'a'))
        before = tree(self.d)
        status, out, _ = self.tidy()
        self.assertEqual(status, 0)
        self.assertEqual(tree(self.d), before)
        lines = out.splitlines()
        self.assertRegex(lines[0], rf'^remove  readings/pass-1  \d+\.\d MB  10\.0 days old  readings/pass-1: recordings\.json, sweep-plans\.json, {BUILD}/batches, {BUILD}/report\.json, 1 \*\.log$')
        self.assertRegex(lines[1], r'^to remove: \d+\.\d MB from 1 passes$')
        self.assertRegex(lines[2], r'^keep    readings/pass-2  \d+\.\d MB  ended less than 3 days ago$')
        self.assertRegex(lines[3], r"^not a pass's, left alone: 1 folders under readings/ and out/, \d+\.\d MB$")
        self.assertEqual(lines[4:], ['0 passes have nothing left to remove', 'nothing was removed: --apply removes'])

    def test_a_path_that_cannot_be_removed_is_named_the_rest_goes_and_the_status_is_1(self):
        reading = self.a_reading(1)
        locked = os.path.join(reading, BUILD, 'batches', 'pages-000')
        os.chmod(locked, 0o500); self.addCleanup(os.chmod, locked, 0o700)
        status, out, err = self.tidy('--apply')
        self.assertEqual(status, 1)
        self.assertIn('not removed: ', err); self.assertIn('pages-000', err)
        self.assertFalse(os.path.exists(os.path.join(reading, 'recordings.json')))


    def test_a_removal_that_is_interrupted_has_already_made_the_pass_one_a_replay_refuses(self):
        reading = self.a_reading(1)
        real, removed = tp.delete, []
        def once(path, failed):
            if removed: raise KeyboardInterrupt
            removed.append(path); real(path, failed)
        with mock.patch.object(tp, 'delete', once), self.assertRaises(KeyboardInterrupt): self.tidy('--apply')
        with self.assertRaisesRegex(SystemExit, 'was not read with dev_loop.sh --record'): replay_pass.read_index(reading)

    def test_a_marked_out_folder_whose_pass_json_cannot_be_read_stops_the_tidy(self):
        _, out = self.a_pass(1, only='18527')
        write(os.path.join(out, 'pass.json'), ''); write(os.path.join(out, 'keep'), ''); age(out, OLD)
        before = tree(self.home)
        status, _, err = self.tidy('--apply')
        self.assertEqual(status, 2)
        self.assertIn(f'{out} has a keep file and a pass.json that cannot be read', err)
        self.assertEqual(tree(self.home), before)

    def test_a_replayed_reading_scored_again_lately_keeps_the_replay_it_is_part_of(self):
        replay = self.at('out', 'replay'); write(os.path.join(replay, 'replayed', 'r.json')); write(os.path.join(replay, 'pass.json'), json.dumps({'readings': os.path.join(replay, 'replayed'), 'replay': True}))
        age(replay, OLD)
        write(self.at('out', 'again', 'pass.json'), json.dumps({'readings': os.path.join(replay, 'replayed'), 'scoreOnly': True}))
        self.applied()
        self.assertTrue(os.path.exists(os.path.join(replay, 'replayed', 'r.json')))


class AfterPass(Home):
    def test_a_home_with_tidy_json_is_tidied(self):
        self.a_reading(1); write(self.at(tp.TIDIED), '{}')
        status, out, _ = self.tidy('--after-pass')
        self.assertEqual(status, 0); self.assertIn('from 1 passes', out)
        self.assertTrue(self.tidied(1))

    def test_a_home_with_nothing_to_remove_is_given_tidy_json(self):
        self.a_reading(1, days=1)
        self.assertEqual(self.tidy('--after-pass')[0], 0)
        self.assertTrue(os.path.exists(self.at(tp.TIDIED)))

    def test_the_first_removal_is_left_to_a_hand_and_after_it_a_pass_tidies(self):
        self.a_reading(1)
        before = tree(self.home)
        status, out, _ = self.tidy('--after-pass')
        self.assertEqual((status, out.count('\n')), (0, 1))
        self.assertIn('the first `dev_loop.py tidy --apply`', out)
        self.assertEqual(tree(self.home), before)
        self.applied()
        self.a_reading(2)
        self.tidy('--after-pass')
        self.assertTrue(self.tidied(2))


class Tidied(Home):
    def test_it_keeps_its_figure_and_scores_has_nothing_more_to_go_and_cannot_be_replayed(self):
        reading, out = self.a_pass(1, only='18527')
        kept = {name: tree(out)[name] for name in ('dev-figure.json', 'pass.json', 'scored/round/misses.json')}
        self.applied()
        self.assertEqual({name: tree(out)[name] for name in kept}, kept)
        _, again, _ = self.tidy()
        self.assertIn('to remove: 0.0 MB from 0 passes', again)
        self.assertIn('1 passes have nothing left to remove', again)
        with self.assertRaisesRegex(SystemExit, 'was not read with dev_loop.sh --record'): replay_pass.read_index(reading)


class FreeSpace(Home):
    def free(self, bytes_free):
        err = io.StringIO()
        with mock.patch.object(tp.shutil, 'disk_usage', return_value=mock.Mock(free=bytes_free)), contextlib.redirect_stderr(err): status = dl.main(['free-space'])
        self.assertEqual(status, 0)
        return err.getvalue()

    def test_under_60_gb_is_said_and_60_gb_is_not(self):
        self.assertEqual(self.free(60 * tp.GB - 1), f'dev_loop.sh: only 59 GB is free on the drive of {self.home}: dev_loop.py tidy lists what can go\n')
        self.assertEqual(self.free(60 * tp.GB), '')


class TheScript(unittest.TestCase):
    """dev_loop.sh with test_dev_loop's stand-ins, and the real tidy."""
    def setUp(self):
        self.d = os.path.realpath(tempfile.mkdtemp()); self.addCleanup(shutil.rmtree, self.d)
        self.old = os.path.join(self.d, 'home', 'readings', 'pass-0')
        write(os.path.join(self.old, 'recordings.json')); age(self.old, OLD)
        write(os.path.join(self.d, 'home', tp.TIDIED), '{}')

    def run_pass(self, how, *args, tidy='', npx=None):
        """`tidy` and `free-space` are dev_loop.py's own, unless `tidy` gives what runs in the place of the first; every other python3 is test_dev_loop's stand-in."""
        first = os.path.join(self.d, 'first'); os.makedirs(first, exist_ok=True)
        order = os.path.join(self.d, 'order')
        loop_tests.write_fake(first, 'python3', f'case "$1 $2" in */dev_loop.py\\ free-space) echo free-space >> {order} ;; '
                                                f'*/dev_loop.py\\ tidy) {tidy or f"exec {sys.executable} \"$@\""} ;; *) exec {self.d}/python3 "$@" ;; esac')
        npx = npx or (f'echo read >> {order}; mkdir -p test-results/announcement-emulator; echo {{}} > test-results/report.json; echo {{}} > test-results/announcement-emulator/run.json')
        stand_ins = loop_tests.OneReadingHeldBack()
        path = os.pathsep.join((first, self.d, loop_tests.path_without_atomaut()))
        if '--only' in args:
            stand_ins.a_before(self.d)
            return stand_ins.only_pass(self.d, *args, npx=npx, PATH=path)
        return stand_ins.whole_pass(self.d, how=how, args=args, npx=npx, PATH=path)

    def tidied(self): return not os.path.exists(os.path.join(self.old, 'recordings.json'))

    def test_a_full_pass_tidies_an_old_pass_and_says_the_free_space_before_the_first_page_is_read(self):
        done = self.run_pass(loop_tests.A_PASS)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertTrue(self.tidied(), done.stdout + done.stderr)
        with open(os.path.join(self.d, 'order')) as f: self.assertEqual(f.read().split()[:2], ['free-space', 'read'])

    def test_an_only_pass_tidies_an_old_pass(self):
        done = self.run_pass(loop_tests.HOW, '--only', '18527')
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertTrue(self.tidied(), done.stdout + done.stderr)

    def test_a_tidy_that_fails_leaves_the_exit_status_as_it_was(self):
        for how, args, status in ((loop_tests.A_PASS, (), 0), (loop_tests.HOW, ('--only', '18527'), 0)):
            with self.subTest(args):
                done = self.run_pass(how, *args, tidy='exit 1')
                self.assertEqual(done.returncode, status, done.stderr)
                self.assertIn('the older passes were not tidied', done.stderr)
                for name in ('out', 'before', 'home/readings/pass-1'): shutil.rmtree(os.path.join(self.d, name), ignore_errors=True)
                shutil.rmtree(os.path.join(self.d, 'home', 'projects'))


if __name__ == '__main__': unittest.main()
