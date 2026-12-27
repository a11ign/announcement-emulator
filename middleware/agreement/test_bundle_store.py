"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_bundle_store.py'   (from the repository root)

A11-1032: the store a replay takes its bundle from. The bundles are small made-up folders."""
import contextlib, io, os, shutil, subprocess, sys, tempfile, threading, time, unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import quiet_monitoring  # noqa: E402,F401
import bundle_store as bs
import compare_replays as cr
import replay_pass as rp

BUILD = '160.0.8195.19'


def write(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f: f.write(text)
    return path


class Stored(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup)
        self.d = os.path.realpath(folder.name)
        env = mock.patch.dict(os.environ, {'HOME': self.d}); env.start(); self.addCleanup(env.stop)
        self.store = os.path.join(self.d, '.local', 'share', 'a11ign', 'replay-bundles')

    def home(self, name, said='one'):
        """A loop home whose bundle says `said`."""
        home = os.path.join(self.d, name); bundle = os.path.join(home, 'cache', BUILD, '0.0.0-linux-x64')
        write(os.path.join(bundle, 'python', 'bin', 'python3.13'), said)
        return home

    def bundle(self, home): return rp.bundle_of(home, BUILD)

    def entries(self): return sorted(name for name in os.listdir(self.store) if name not in ('locks', 'store.lock'))

    def taken(self, home, limit=bs.STORE_LIMIT):
        with bs.held(limit) as store: return store.take(home, BUILD, rp.bundle_of)

    def holder(self, home):
        """Another process that holds the bundle of `home` until it is killed."""
        code = ('import sys, time; sys.path.insert(0, sys.argv[1]); import bundle_store as bs, replay_pass as rp\n'
                'with bs.held() as store:\n    print(store.take(sys.argv[2], sys.argv[3], rp.bundle_of)[0], flush=True); time.sleep(120)')
        running = subprocess.Popen([sys.executable, '-c', code, os.path.dirname(bs.__file__), home, BUILD], stdout=subprocess.PIPE, text=True)
        self.addCleanup(running.wait); self.addCleanup(running.kill); self.addCleanup(running.stdout.close)
        return running, running.stdout.readline().strip()

    def test_the_hash_of_a_bundle_and_the_key_of_an_answer_are_the_ones_remembered_answers_have(self):
        tree = os.path.join(self.d, 'tree'); write(os.path.join(tree, 'a.txt'), 'one'); write(os.path.join(tree, 'sub', 'b'), 'two')
        write(os.path.join(tree, '__pycache__', 'x.pyc'), 'compiled')
        hashes = bs.hashes_under(tree)
        # the tree's hash worked out with compare_replays.py of fe18dd0b, before the store; the key with FORMAT 2, whose answers are a page's (A11-1047)
        self.assertEqual(bs.tree_hash(hashes), 'ec2dbb380cfa8791dfed2db701b2f9054a82a0468449dcd47844457ed6087ea0')
        self.assertEqual(cr.key_of(cr.Side(None, hashes), 'B', 'R', 'P'), '975e21beacec065e9cd96690f8e7c698d02d596d4d401c8502d54952f8c4da92')

    def test_an_entry_is_a_copy_named_by_the_hash_with_links_times_and_compiled_files(self):
        home = self.home('a'); source = self.bundle(home); python = os.path.join(source, 'python', 'bin', 'python3.13')
        os.symlink('python3.13', os.path.join(source, 'python', 'bin', 'python3'))
        write(os.path.join(source, '__pycache__', 'x.pyc'), 'compiled'); os.utime(python, (1000, 1000))
        entry, digest = self.taken(home)
        self.assertEqual((entry, digest), (os.path.join(self.store, digest), bs.tree_hash(bs.hashes_under(source))))
        self.assertEqual(os.readlink(os.path.join(entry, 'python', 'bin', 'python3')), 'python3.13')
        self.assertEqual(os.stat(os.path.join(entry, 'python', 'bin', 'python3.13')).st_mtime, 1000)
        self.assertTrue(os.path.exists(os.path.join(entry, '__pycache__', 'x.pyc')))
        self.assertEqual(os.stat(self.store).st_mode & 0o777, 0o700)
        write(python, 'written in place')      # a copy, and not a hard link
        with open(os.path.join(entry, 'python', 'bin', 'python3.13')) as f: self.assertEqual(f.read(), 'one')

    def test_a_run_looks_at_a_home_once_and_homes_with_one_content_share_one_entry(self):
        first, second = self.home('a'), self.home('b')
        with bs.held() as store, mock.patch.object(bs, 'copy_whole', wraps=bs.copy_whole) as copy:
            taken = store.take(first, BUILD, rp.bundle_of)
            shutil.rmtree(os.path.join(first, 'cache'))
            self.assertEqual(store.take(first, BUILD, rp.bundle_of), taken)
            self.assertEqual(store.take(second, BUILD, rp.bundle_of), taken)
        self.assertEqual(copy.call_count, 1)

    def test_an_entry_another_process_holds_stays_and_one_nobody_holds_goes(self):
        running, held = self.holder(self.home('a', 'held'))
        self.taken(self.home('b', 'free'), limit=0)
        self.assertEqual(self.entries(), [os.path.basename(held)])
        running.kill(); running.wait()
        bs.tidy(self.store, limit=0)
        self.assertEqual(self.entries(), [])
        self.assertEqual(os.listdir(os.path.join(self.store, 'locks')), [])

    def test_the_least_recently_used_goes_first_and_a_use_counts_as_now(self):
        homes = [self.home(name, name * 100) for name in ('a', 'b', 'c')]
        entries = [self.taken(home)[0] for home in homes]
        for age, entry in enumerate(entries, 1): os.utime(entry, (age, age))
        self.taken(homes[0])      # the oldest is used again
        bs.tidy(self.store, limit=250)
        self.assertEqual(self.entries(), sorted(os.path.basename(e) for e in (entries[0], entries[2])))

    def test_the_store_is_tidied_after_a_run_that_failed_and_a_left_over_copy_goes(self):
        os.makedirs(os.path.join(self.store, 'x.writing'))
        with self.assertRaises(KeyError), bs.held(limit=0) as store:
            store.take(self.home('a'), BUILD, rp.bundle_of); raise KeyError
        self.assertEqual(self.entries(), [])

    def test_a_tidy_that_fails_is_said_and_does_not_hide_the_runs_result(self):
        err = io.StringIO()
        with mock.patch.object(bs, 'tidy', side_effect=OSError('full')), contextlib.redirect_stderr(err):
            with bs.held(): pass
        self.assertIn('not tidied: full', err.getvalue())

    def test_a_source_that_changes_while_it_is_copied_is_copied_again(self):
        home = self.home('a'); real, copies = shutil.copytree, []
        def copytree(source, to, *args, **kwargs):      # copytree calls itself for each folder: the first call is the whole copy
            real(source, to, *args, **kwargs)
            if to.endswith('.writing'):
                copies.append(to)
                if len(copies) == 1: write(os.path.join(source, 'python', 'bin', 'python3.13'), 'two')
        with mock.patch.object(bs.shutil, 'copytree', copytree): entry, _ = self.taken(home)
        self.assertEqual(len(copies), 2)
        self.assertEqual(entry, os.path.join(self.store, bs.tree_hash(bs.hashes_under(self.bundle(home)))))
        self.assertEqual(self.entries(), [os.path.basename(entry)])

    def test_a_source_that_never_holds_still_ends_the_run(self):
        home = self.home('a'); real, copies = shutil.copytree, []
        def copytree(source, to, *args, **kwargs):
            real(source, to, *args, **kwargs)
            if to.endswith('.writing'): copies.append(to); write(os.path.join(source, 'python', 'bin', 'python3.13'), f'change {len(copies)}')
        with mock.patch.object(bs.shutil, 'copytree', copytree), self.assertRaises(bs.Changing): self.taken(home)
        self.assertEqual((len(copies), self.entries()), (bs.CHANGED_TRIES, []))

    def test_a_missing_bundle_with_no_build_under_way_is_refused_at_once(self):
        with mock.patch.object(bs.time, 'sleep', side_effect=AssertionError('waited')), self.assertRaises(SystemExit) as refused: self.taken(os.path.join(self.d, 'none'))
        self.assertIn('has 0 bundles', str(refused.exception))

    def test_a_missing_bundle_is_waited_for_while_a_build_is_under_way(self):
        home = os.path.join(self.d, 'a'); marker = write(os.path.join(home, 'build.unfinished'), '')
        def build_ends(seconds): self.home('a'); os.remove(marker)
        with mock.patch.object(bs.time, 'sleep', build_ends): entry, _ = self.taken(home)
        self.assertEqual(self.entries(), [os.path.basename(entry)])

    def test_a_build_that_ends_while_the_bundle_is_looked_for_is_still_looked_at_again(self):
        home = os.path.join(self.d, 'a'); marker = write(os.path.join(home, 'build.unfinished'), '')
        def find(at, build):
            if os.path.exists(marker):
                os.remove(marker); self.home('a'); raise SystemExit('not there yet')
            return rp.bundle_of(at, build)
        with bs.held() as store, mock.patch.object(bs.time, 'sleep'): entry, _ = store.take(home, BUILD, find)
        self.assertTrue(os.path.isdir(entry))

    def test_what_a_killed_copy_left_is_not_in_the_way_of_the_next(self):
        home = self.home('a'); digest = bs.tree_hash(bs.hashes_under(self.bundle(home)))
        write(os.path.join(self.store, digest + '.writing', 'half'), 'x')
        entry, _ = self.taken(home)
        self.assertEqual(os.listdir(entry), ['python'])

    def test_the_wait_for_a_build_has_an_end(self):
        home = os.path.join(self.d, 'a'); write(os.path.join(home, 'build.unfinished'), '')
        with mock.patch.object(bs, 'SOURCE_WAIT', 0), self.assertRaises(SystemExit): self.taken(home)

    def test_a_bundle_with_no_file_left_is_not_stored(self):
        home = self.home('a'); os.remove(os.path.join(self.bundle(home), 'python', 'bin', 'python3.13'))
        with self.assertRaises(bs.Changing): self.taken(home)
        self.assertEqual(self.entries(), [])

    def test_a_damaged_entry_is_copied_again_and_one_another_run_holds_is_refused_by_name(self):
        home = self.home('a'); entry, _ = self.taken(home)
        damage = os.path.join(entry, 'python', 'bin', 'python3.13')
        write(damage, 'damaged')
        self.taken(home)
        with open(damage) as f: self.assertEqual(f.read(), 'one')
        running, _ = self.holder(home); write(damage, 'damaged')
        write(os.path.join(home, 'build.unfinished'), '')
        with mock.patch.object(bs.time, 'sleep', side_effect=AssertionError('waited')), self.assertRaises(bs.Damaged) as refused: self.taken(home)
        self.assertIn(entry, str(refused.exception))
        with open(damage) as f: self.assertEqual(f.read(), 'damaged')

    def test_two_takes_at_once_make_one_entry(self):
        home = self.home('a'); real, copies, found = shutil.copytree, [], []
        def copytree(source, to, *args, **kwargs):
            if to.endswith('.writing'): copies.append(to); time.sleep(0.3)
            real(source, to, *args, **kwargs)
        with mock.patch.object(bs.shutil, 'copytree', copytree):
            runs = [threading.Thread(target=lambda: found.append(self.taken(home))) for _ in range(2)]
            for run in runs: run.start()
            for run in runs: run.join()
        self.assertEqual((len(copies), len(found), len(set(found))), (1, 2, 1))


if __name__ == '__main__': unittest.main()
