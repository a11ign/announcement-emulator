"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_compare_replays.py'   (from the repository root)

A11-1006: the comparison that remembers its answers, with no NVDA and no browser. The bundle is made up: its `python3` is a small script that counts its calls and answers from the tree it was given."""
import contextlib, gzip, io, json, os, shutil, subprocess, sys, tempfile, time, unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import quiet_monitoring  # noqa: E402,F401
import compare_replays as cr
import replay_pass as rp

SCRIPT = os.path.abspath(cr.__file__)
BUILD = '160.0.8195.19'
ADDRESS = 'http://127.0.0.1:{}/a-third-partys-page'
WORDS = 'a third party said this'

# The made-up bundle's python3: `-I <tree>/middleware/runtime/replay.py <recording> --report-focus --out <out>`
FAKE_PYTHON = r'''#!{python}
import gzip, json, os, sys, time
replay, recording, out = sys.argv[2], sys.argv[3], sys.argv[-1]
tree = os.path.dirname(os.path.dirname(os.path.dirname(replay)))
def read(path):
    with open(os.path.join(tree, path), encoding='utf-8') as f: return f.read()
told = json.loads(read('middleware/runtime/behaviour.json'))
with gzip.open(recording, 'rt', encoding='utf-8') as f: rows = [json.loads(line) for line in f]
port = next(int(url.split(':')[2].split('/')[0]) for row in rows if (url := (row.get('body') or {{}}).get('url')))
with open({log!r}, 'a') as f: f.write(json.dumps([rows[0]['file'], os.path.basename(tree)]) + '\n')      # `file`: the recording the page was cut from
time.sleep(told.get('sleep', 0))
if told.get('fail'): sys.exit('Traceback (most recent call last):\nValueError: ' + {words!r})
url = {address!r}.format(port)
if told.get('rewrite'):
    with open(os.path.join(os.environ['EMU_DOWNLOADS'], 'changed-under-us'), 'a') as f: f.write('x')
speech = [{{'kind': 'speech', 'cause': 'focus', 'page': 1, 'url': url, 'text': {words!r} + told.get('said', ''), 'ms': time.time()}}]
planned = {{'planned': {{'error': 'x'}}}} if told.get('plannedError') else {{}}
sweeperError = [{{'kind': 'error', 'where': 'sweeper'}}] if told.get('sweeperError') else []
sweep = {{**planned, 'kind': 'sweep', 'page': 1, 'url': url, 'lists': {{'links': told.get('links', ['one', 'two', 'three'])}}, 'counts': {{'links': len(told.get('links', [1, 2, 3]))}}, 'ms': int(time.time() * 1000)}}
read_ = [read('emu/e.py'), read('q3/nvda.ini'), read('q2/stubs.py'), os.environ.get('AE_SWEEP_PLANS') is not None, os.environ.get('EMU_NVDA_INI'), replay]
with open(out, 'w', encoding='utf-8') as f: json.dump({{'records': speech + sweeperError + [sweep], 'stats': {{'speechMs': time.time(), 'sweepMs': [time.time()], 'ends': told.get('ends', 'steps'), 'failedSweeps': told.get('failedSweeps', 0)}}, 'read': read_}}, f)
'''


def write(path, text=''):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f: f.write(text)
    return path


class Host(unittest.TestCase):
    """A dev-loop home with a bundle and a pass of two recordings (ports 18001 and 18002, the second the longer), and two checkouts, `base` and `other`, alike."""
    def setUp(self):
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup)
        self.d = os.path.realpath(folder.name)
        self.log = os.path.join(self.d, 'replays.log'); self.asked = os.path.join(self.d, 'atomaut.log')
        self.home = os.path.join(self.d, 'dev-loop'); self.pass_ = os.path.join(self.home, 'readings', 'pass-1'); self.store = os.path.join(self.d, '.local', 'share', 'a11ign', 'replay-answers')
        self.bundle = os.path.join(self.home, 'cache', BUILD, '0.0.0-linux-x64')
        python = write(os.path.join(self.bundle, 'python', 'bin', 'python3'), FAKE_PYTHON.format(python=sys.executable, log=self.log, words=WORDS, address=ADDRESS))
        os.chmod(python, 0o755)
        self.recordings = {port: self.recording(port, worked) for port, worked in ((18001, 10), (18002, 1000))}
        rp.loop.write_json(os.path.join(self.pass_, rp.RECORDINGS), {'commit': 'abc', 'bind': '127.0.0.1', 'builds': {BUILD: {}}})
        self.only = write(os.path.join(self.pass_, rp.ONLY), '18001,18002\n')      # a reading of a few pages, which `--recordings pass-1` alone runs (A11-1034)
        self.base, self.other = self.checkout('base'), self.checkout('other')
        atomaut = write(os.path.join(self.d, 'bin', 'atomaut'), f'#!{sys.executable}\nimport os, sys\nopen({self.asked!r}, "a").write(" ".join(sys.argv[1:3]) + "\\n")\n'
                        'rest = sys.argv[sys.argv.index("--") + 1:]\nos.execv(rest[0], rest)\n')
        os.chmod(atomaut, 0o755)

    def recording(self, port, worked):
        batch = os.path.join(self.pass_, BUILD, 'batches', f'pages-{port}')
        path = os.path.join(batch, f'recording-{port - 18000}.jsonl.gz'); url = ADDRESS.format(port)
        self.rows(path, [{'k': 'meta'}, {'k': 'ready', 'body': {'t': port}}, {'k': 'snap', 'body': {'page': 0, 't': port, 'url': url}}, {'k': 'drained', 'id': 1}])
        rp.loop.write_json(os.path.join(batch, 'records-0.json'), [{'kind': 'start', 'what': 'tree-source', 't': port}, {'kind': 'observe', 'what': 'navigation', 't': port, 'url': url}])
        rp.loop.write_json(os.path.join(batch, 'report.json'), {'suites': [{'specs': [{'title': rp.WALK + url, 'tests': [{'results': [{'parallelIndex': 0}]}]}]}]})
        rp.loop.write_json(os.path.join(batch, 'run.json'), {'workers': [{'speechMs': worked, 'sweepMs': []}]})
        return path

    def rows(self, path, rows):
        rows = [{**row, 'file': os.path.basename(path)} if row['k'] == 'meta' else row for row in rows]
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with gzip.open(path, 'wt', encoding='utf-8') as f: f.write(''.join(json.dumps(row, separators=(',', ':')) + '\n' for row in rows))      # as the runtime writes them

    def checkout(self, name):
        root = os.path.join(self.d, name)
        for path, text in (('middleware/runtime/replay.py', ''), ('middleware/runtime/behaviour.json', '{}'), ('middleware/runtime/predictor/speaking.py', 'says'), ('emu/e.py', 'e'), ('q2/stubs.py', 's'), ('q3/nvda.ini', 'n'),
                           ('README.md', 'not counted')):
            write(os.path.join(root, path), text)
        for args in (('init', '-q'), ('add', '.'), ('-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', 't')): subprocess.run(['git', '-C', root, *args], check=True)
        return root

    def plans(self, *ports, **plan): write(os.path.join(self.pass_, rp.SWEEP_PLANS), json.dumps({ADDRESS.format(port): plan for port in ports}))

    def behave(self, root, **told): write(os.path.join(root, 'middleware', 'runtime', 'behaviour.json'), json.dumps(told))

    def environ(self, **more):
        kept = {k: v for k, v in os.environ.items() if not k.startswith(('ATOMAUT_', 'AE_', 'EMU_', 'COMPARE_'))}
        return {**kept, 'HOME': self.d, 'DEV_LOOP_HOME': self.home, 'PATH': os.path.join(self.d, 'bin') + os.pathsep + '/usr/bin' + os.pathsep + '/bin', **more}

    def start(self, *args, env=None):
        return subprocess.Popen([sys.executable, SCRIPT, self.base, self.other, '--recordings', 'pass-1', *args], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=self.environ(**(env or {})))

    def compare(self, *args, env=None):
        running = self.start(*args, env=env); out, err = running.communicate()
        return running.returncode, out, err

    def replays(self):
        """[(recording, side)] replayed since the last call."""
        if not os.path.exists(self.log): return []
        with open(self.log) as f: lines = [tuple(json.loads(line)) for line in f]
        os.remove(self.log)
        return lines

    def asks(self):
        if not os.path.exists(self.asked): return []
        with open(self.asked) as f: lines = f.read().splitlines()
        os.remove(self.asked)
        return lines

    def assertEnds(self, status, result):
        self.assertEqual(result[0], status, result[1] + result[2])
        return result[1]


class Memory(Host):
    def test_the_same_tree_is_replayed_once_and_a_second_run_replays_nothing_and_asks_for_no_lease(self):
        first = self.assertEnds(0, self.compare())
        self.assertEqual([side for _, side in self.replays()], ['base', 'base'])      # one answer for each recording: the two trees are alike
        self.assertIn('budget run', self.asks())
        self.assertIn('2 same, 0 different, 0 failed; pages: 2; answers: 0 remembered, 2 replayed', first)
        second = self.assertEnds(0, self.compare())
        self.assertEqual((self.replays(), self.asks()), ([], []))
        self.assertIn('answers: 2 remembered, 0 replayed', second)

    def test_one_line_changed_in_a_counted_folder_is_a_miss_for_that_side_alone(self):
        self.assertEnds(0, self.compare()); self.replays()
        for path in ('middleware/runtime/predictor/speaking.py', 'emu/e.py', 'q2/stubs.py', 'q3/nvda.ini', 'middleware/runtime/new_and_not_added.py'):
            with self.subTest(path):
                write(os.path.join(self.other, path), f'changed: {path}')
                out = self.compare()[1]
                self.assertEqual([side for _, side in self.replays()], ['other', 'other'])
                self.assertIn('base remembered, other replayed', out)

    def test_a_test_or_a_file_outside_the_counted_folders_is_no_change(self):
        self.assertEnds(0, self.compare()); self.replays()
        write(os.path.join(self.other, 'middleware', 'runtime', 'test_speaking.py'), 'a new test')
        write(os.path.join(self.other, 'README.md'), 'changed')
        self.assertEnds(0, self.compare())
        self.assertEqual(self.replays(), [])

    def test_a_changed_bundle_recording_or_plans_file_and_other_options_are_each_a_miss(self):
        self.assertEnds(0, self.compare()); self.replays()
        def bundle(): write(os.path.join(self.bundle, 'nvda-src', 'source', 'x.py'), 'changed in place')
        def recording():
            with gzip.open(self.recordings[18001], 'at', encoding='utf-8') as f: f.write('{"k":"tick"}\n')
        def plans(): self.plans(18001, 18002)
        for change, expected in ((bundle, 2), (recording, 1), (plans, 2)):
            with self.subTest(change.__name__):
                change(); self.assertEnds(0, self.compare())
                self.assertEqual(len(self.replays()), expected)
        with self.subTest('--no-plans'):
            self.plans(18001, 18002, caps=1)
            self.assertEnds(0, self.compare('--no-plans'))
            self.assertEqual(self.replays(), [])      # the answers made before there was a plans file
            self.assertEnds(0, self.compare())
            self.assertEqual(len(self.replays()), 2)

    def test_a_page_is_keyed_by_its_own_step_plan_and_not_by_another_pages(self):
        self.plans(18001, 18002)
        self.assertEnds(0, self.compare()); self.replays()
        write(os.path.join(self.pass_, rp.SWEEP_PLANS), json.dumps({ADDRESS.format(18001): {'caps': 1}, ADDRESS.format(18002): {}}))
        self.assertEnds(0, self.compare())
        self.assertEqual({recording for recording, _ in self.replays()}, {'recording-1.jsonl.gz'})

    def test_the_callers_environment_changes_neither_the_answer_nor_the_key(self):
        self.assertEnds(0, self.compare(env={'AE_SWEEP_PLANS': '/nowhere', 'EMU_NVDA_INI': '/elsewhere'})); self.replays()
        [name, *_] = [n for n in os.listdir(self.store) if n.endswith('.answer')]
        read = json.loads(cr.zlib.decompress(cr.recall(self.store, name.removesuffix('.answer'))))['read']
        self.assertEqual(read[3:5], [False, None])
        self.assertEqual(read[5], '<tree>/middleware/runtime/replay.py')      # the copy's folder, which is another every run
        self.assertEnds(0, self.compare())
        self.assertEqual(self.replays(), [])

    def test_a_commit_and_a_clean_checkout_of_it_give_one_key(self):
        with tempfile.TemporaryDirectory() as work, mock.patch.object(cr, 'REPO', self.base):
            commit = cr.export('HEAD', os.path.join(work, 'commit'))
            checkout = cr.export(self.base, os.path.join(work, 'checkout'))
        self.assertEqual(commit.hashes, checkout.hashes)
        self.assertIn('q2/stubs.py', commit.hashes); self.assertNotIn('README.md', commit.hashes)

    def test_a_failed_replay_and_a_walk_the_clock_ended_and_a_damaged_answer_are_replayed_again(self):
        for told, status in (({'fail': True}, 2), ({'ends': 'deadline'}, 1)):
            with self.subTest(told):
                self.behave(self.other, **told)
                for _ in range(2):
                    out = self.assertEnds(status, self.compare())
                    self.assertIn('other', [side for _, side in self.replays()])
                self.assertIn('ValueError; in full:' if status == 2 else 'ended by the real clock', out)
                self.assertNotIn(WORDS, out)
        self.behave(self.other)
        self.assertEnds(0, self.compare()); self.replays()
        [name, *_] = [n for n in os.listdir(self.store) if n.endswith('.answer')]
        with open(os.path.join(self.store, name), 'r+b') as f: f.seek(-1, os.SEEK_END); f.write(b'!')
        self.assertEnds(0, self.compare())
        self.assertEqual(len(self.replays()), 1)

    def test_a_replay_that_lost_a_sweep_is_not_remembered(self):
        for told in ({'failedSweeps': 1}, {'sweeperError': True}, {'plannedError': True}):
            with self.subTest(told):
                self.behave(self.other, **told)
                for _ in range(2):
                    out = self.assertEnds(1, self.compare())
                    self.assertIn('other', [side for _, side in self.replays()])
                    self.assertIn('not remembered: a sweep failed', out)

    def answers(self):
        return {name: cr.zlib.decompress(cr.recall(self.store, name.removesuffix('.answer'))) for name in os.listdir(self.store) if name.endswith('.answer')}

    def test_a_bundle_re_installed_while_a_replay_is_under_way_changes_nothing(self):
        for root in (self.base, self.other): self.behave(root, sleep=2)
        self.assertEnds(0, self.compare()); self.replays()
        undisturbed = self.answers(); shutil.rmtree(self.store)
        one_at_a_time = {cr.BUDGETED: '1', 'ATOMAUT_BUDGET_JOBS': '1', 'PATH': '/usr/bin:/bin'}
        running = self.start(env=one_at_a_time)
        deadline = time.monotonic() + 60
        while not os.path.exists(self.log) and running.poll() is None and time.monotonic() < deadline: time.sleep(0.05)
        # what dev_loop.sh does to its home as a reading starts, with another build of the bundle
        shutil.rmtree(os.path.join(self.home, 'cache', BUILD))
        os.chmod(write(os.path.join(self.bundle, 'python', 'bin', 'python3'), '#!/bin/sh\nexit 7\n'), 0o755)
        out, err = running.communicate()
        self.assertEqual(running.returncode, 0, out + err)
        self.assertIn('2 same, 0 different, 0 failed; pages: 2; answers: 0 remembered, 2 replayed', out)
        self.assertEqual(self.answers(), undisturbed)

    def test_an_answer_made_while_the_bundle_changed_is_neither_told_nor_remembered(self):
        for root in (self.base, self.other): self.behave(root, rewrite=True)
        out = self.assertEnds(2, self.compare())
        self.assertIn('changed while it was replayed', out)
        self.assertEqual([n for n in os.listdir(self.store) if n.endswith('.answer')], [])

    def test_a_crash_exits_2_and_names_its_type_alone(self):
        err = io.StringIO()
        with mock.patch.object(cr, 'compare', side_effect=KeyError(WORDS)), mock.patch.dict(os.environ, {'HOME': self.d}), contextlib.redirect_stderr(err):
            self.assertEqual(cr.main(['base']), 2)
        self.assertEqual(err.getvalue(), 'compare_replays: failed with KeyError\n')

    def test_a_file_that_goes_while_the_store_is_tidied_is_passed_over(self):
        store = cr.private(os.path.join(self.d, 'store'))
        cr.remember(store, 'a', b'x')
        gone = mock.Mock(is_file=mock.Mock(return_value=True), stat=mock.Mock(side_effect=FileNotFoundError))
        with mock.patch.object(cr.os, 'scandir', return_value=[gone, *os.scandir(store)]): cr.tidy(store, set(), limit=0)
        self.assertEqual(os.listdir(store), [])

    def test_the_pass_that_current_points_at_is_resolved_once(self):
        current = os.path.join(self.home, 'recordings', 'current'); os.makedirs(os.path.dirname(current)); os.symlink(self.pass_, current)
        with mock.patch.dict(os.environ, {'DEV_LOOP_HOME': self.home}):
            self.assertEqual({r.readings for r in cr.recordings_of(None)}, {self.pass_})

    def test_two_runs_at_once_that_need_one_answer_make_it_once(self):
        for root in (self.base, self.other): self.behave(root, sleep=1)
        runs = [self.start(), self.start()]
        for running in runs:
            out, err = running.communicate()
            self.assertEqual(running.returncode, 0, out + err)
        self.assertEqual(len(self.replays()), 2)

    def test_the_list_of_cuts_outlives_the_runs_tidying(self):
        with mock.patch.dict(os.environ, self.environ(**{cr.BUDGETED: '1'}), clear=True), mock.patch.object(cr, 'tidy') as tidy, contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(cr.main([self.base, self.other, '--recordings', 'pass-1']), 0)
        kept = {name.split('.')[0] for name in os.listdir(self.store) if name.endswith('.cuts')}
        self.assertEqual(len(kept), 2)
        self.assertLessEqual(kept, tidy.call_args.args[1])

    def test_the_page_with_the_most_rows_is_replayed_first(self):
        self.rows(self.recordings[18001], [{'k': 'meta'}, {'k': 'ready', 'body': {'t': 18001}}, {'k': 'snap', 'body': {'page': 0, 't': 18001, 'url': ADDRESS.format(18001), 'text': ''.join(map(str, range(999)))}}, {'k': 'drained', 'id': 1}])
        self.assertEnds(0, self.compare(env={cr.BUDGETED: '1', 'ATOMAUT_BUDGET_JOBS': '1', 'PATH': '/usr/bin:/bin'}))
        self.assertEqual([recording for recording, _ in self.replays()], ['recording-1.jsonl.gz', 'recording-2.jsonl.gz'])

    def test_the_store_is_readable_by_its_owner_alone(self):
        self.assertEnds(0, self.compare())
        self.assertEqual(os.stat(self.store).st_mode & 0o777, 0o700)

    def test_the_limit_removes_the_least_recently_used_and_none_that_this_run_used(self):
        store = cr.private(os.path.join(self.d, 'store'))
        for age, key in enumerate(('used', 'old', 'new')):
            cr.remember(store, key, b'x' * 100); os.utime(cr.answer_path(store, key), (age, age))
        cr.tidy(store, {'used'}, limit=350)
        self.assertEqual(sorted(os.listdir(store)), ['new.answer', 'used.answer'])


    def test_a_hit_counts_as_used_now(self):
        store = cr.private(os.path.join(self.d, 'store'))
        cr.remember(store, 'k', b'x'); os.utime(cr.answer_path(store, 'k'), (1, 1))
        cr.recall(store, 'k')
        self.assertGreater(os.stat(cr.answer_path(store, 'k')).st_mtime, 1)

    def test_a_store_that_others_could_read_is_closed_to_them(self):
        os.makedirs(self.store); os.chmod(self.store, 0o755)
        cr.private(self.store)
        self.assertEqual(os.stat(self.store).st_mode & 0o777, 0o700)

    def test_no_plans_replays_with_none_though_the_pass_has_them(self):
        self.plans(18001, 18002)
        for args, given in ((('--no-plans',), False), ((), True)):
            with self.subTest(args):
                shutil.rmtree(self.store, ignore_errors=True)
                self.assertEnds(0, self.compare(*args))
                [name, *_] = [n for n in os.listdir(self.store) if n.endswith('.answer')]
                self.assertEqual(json.loads(cr.zlib.decompress(cr.recall(self.store, name.removesuffix('.answer'))))['read'][3], given)

    def test_a_deleted_file_is_left_out_and_a_commit_holds_no_test(self):
        write(os.path.join(self.base, 'emu', 'test_e.py'), 'a test')
        for args in (('add', '.'), ('-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', 'a test')): subprocess.run(['git', '-C', self.base, *args], check=True)
        os.remove(os.path.join(self.base, 'emu', 'e.py'))
        with tempfile.TemporaryDirectory() as work, mock.patch.object(cr, 'REPO', self.base):
            self.assertNotIn('emu/e.py', cr.export(self.base, os.path.join(work, 'checkout')).hashes)
            committed = cr.export('HEAD', os.path.join(work, 'commit')).hashes
        self.assertIn('emu/e.py', committed); self.assertNotIn('emu/test_e.py', committed)

    def test_a_side_with_no_replay_is_refused(self):
        os.remove(os.path.join(self.other, 'middleware', 'runtime', 'replay.py'))
        status, out, err = self.compare()
        self.assertEqual(status, 2, out + err)
        self.assertIn('has no middleware/runtime/replay.py', err)

    def test_no_lease_is_asked_for_by_a_run_that_was_started_again_or_holds_one(self):
        path = os.path.join(self.d, 'bin')
        self.assertEqual(cr.lease_to_ask({'PATH': path}), os.path.join(path, 'atomaut'))
        for name in (cr.BUDGETED, 'ATOMAUT_BUDGET_JOBS'):
            with self.subTest(name): self.assertIsNone(cr.lease_to_ask({'PATH': path, name: '1'}))
        self.assertIsNone(cr.lease_to_ask({'PATH': self.home}))


KEPT = 'nvda-src/source/mathPres/MathCAT/speech.py'      # a file a tree's keep list may name (A11-1241)
ASSETS = 'nvda-src/include/nvda-mathcat/assets'
NVDA = {'commit': '4bdd1e4c' * 5, 'python': '3.13.1'}


class OfBothSides(Host):
    """A11-1241: the recorded pass's bundle may lack what a newer tree names. The recorded one is `self.bundle`; `installed` makes others where a host keeps them."""
    def setUp(self):
        super().setUp()
        self.told(self.bundle)

    def told(self, folder, commit=NVDA['commit'], python=NVDA['python']):
        write(os.path.join(folder, 'bundle.json'), json.dumps({'nvda': {'commit': commit}, 'python': python}))

    def bundle_at(self, folder, *holds, age=0, **told):
        python = write(os.path.join(folder, 'python', 'bin', 'python3'), FAKE_PYTHON.format(python=sys.executable, log=self.used_log(folder), words=WORDS, address=ADDRESS))
        os.chmod(python, 0o755)
        for path in holds: write(os.path.join(folder, path), path)
        self.told(folder, **told)
        when = time.time() - age; os.utime(folder, (when, when))
        return folder

    def installed(self, home, *holds, **how):
        return self.bundle_at(os.path.join(self.d, '.local', 'share', 'a11ign', home, 'cache', BUILD, '0.0.0-linux-x64'), *holds, **how)

    def used_log(self, folder): return os.path.join(self.d, 'used-' + os.path.relpath(folder, self.d).replace(os.sep, '-'))

    def replayed_with(self, folder):
        """The sides replayed with the bundle `folder` since the last call."""
        self.log, kept = self.used_log(folder), self.log
        try: return sorted(side for _, side in self.replays())
        finally: self.log = kept

    def needs(self, root, *paths): write(os.path.join(root, cr.KEEP_LIST), '# traced\n' + ''.join(f'{path}\n' for path in paths))

    def both_need(self, *paths):
        for root in (self.base, self.other): self.needs(root, *paths)

    def test_a_recorded_bundle_that_lacks_a_listed_file_is_replaced_for_both_sides_and_it_is_said(self):
        self.both_need(KEPT, 'emu/e.py', 'nvda-src/source/speech.py')
        whole = self.installed('whole', KEPT, 'nvda-src/source/speech.py', age=50)
        older = self.installed('older', KEPT, 'nvda-src/source/speech.py', age=90)
        for name, how in (('another-nvda', {'commit': '5d92106f' * 5}), ('another-python', {'python': '3.12.0'})):
            self.installed(name, KEPT, 'nvda-src/source/speech.py', **how)
        self.installed('partly', KEPT)
        building = self.installed('being-built', KEPT, 'nvda-src/source/speech.py')
        write(os.path.join(cr.bundle_store.home_of(building), 'build.unfinished'))
        said = self.assertEnds(0, self.compare())
        self.assertEqual(self.replayed_with(whole), ['base', 'base'])
        self.assertEqual((self.replayed_with(self.bundle), self.replayed_with(older)), ([], []))
        line = f'the recorded bundle of {BUILD} in {self.home} lacks 2 files that these trees need, such as {KEPT}, nvda-src/source/speech.py: both sides replay with the one of {cr.bundle_store.home_of(whole)}'
        self.assertEqual(said.count(line), 1, said)      # once for the two recordings of one build

    def test_a_recorded_bundle_that_holds_all_is_used_though_a_newer_one_is_installed(self):
        self.both_need(KEPT, 'nvda-src/source/lib.py')
        write(os.path.join(self.bundle, KEPT)); write(os.path.join(self.bundle, 'nvda-src/source/lib.pyc'))      # a .py shipped as its .pyc
        newer = self.installed('newer', KEPT, 'nvda-src/source/lib.py')
        said = self.assertEnds(0, self.compare())
        self.assertEqual(self.replayed_with(newer), [])
        self.assertEqual([side for _, side in self.replays()], ['base', 'base'])
        self.assertNotIn('recorded bundle', said)

    def test_each_of_the_two_trees_is_asked(self):
        for needing in (self.base, self.other):
            with self.subTest(needing=os.path.basename(needing)):
                self.setUp()
                needing = os.path.join(self.d, os.path.basename(needing))
                self.needs(needing, KEPT)
                whole = self.installed('whole', KEPT)
                self.assertEnds(0, self.compare())
                self.assertEqual(self.replayed_with(self.bundle), [])
                self.assertTrue(self.replayed_with(whole))

    def test_mathcats_assets_are_needed_where_the_tree_starts_it_though_no_trace_lists_them(self):
        self.both_need('nvda-src/source/speech.py')
        for root in (self.base, self.other): write(os.path.join(root, 'emu', 'mathcat_standin.py'))
        for path in ('nvda-src/source/speech.py', f'{ASSETS}/libmathcat_py.so'): write(os.path.join(self.bundle, path))
        code, out, err = self.compare()
        self.assertEqual((code, self.replays()), (2, []), out + err)
        self.assertIn(f'lacks 1 files that these trees need, such as {ASSETS}/Rules', err)

    def test_a_tree_needs_the_listed_files_of_nvda_and_of_python_and_no_others(self):
        listed = '# traced\nnvda-src/source/a.py\npython/lib/b.py\nmiddleware/runtime/c.py\n'
        self.assertEqual(cr.bundle_store.needed_by(listed, False), {'nvda-src/source/a.py', 'python/lib/b.py'})

    def test_mathcats_assets_without_its_provider_do_not_make_a_bundle_fit(self):
        self.both_need(KEPT)
        for root in (self.base, self.other): write(os.path.join(root, 'emu', 'mathcat_standin.py'))
        for path in (f'{ASSETS}/libmathcat_py.so', f'{ASSETS}/Rules/prefs.yaml'): write(os.path.join(self.bundle, path))
        whole = self.installed('whole', KEPT, f'{ASSETS}/libmathcat_py.so', f'{ASSETS}/Rules/prefs.yaml')
        self.assertEnds(0, self.compare())
        self.assertEqual(self.replayed_with(whole), ['base', 'base'])

    def test_with_no_installed_bundle_of_the_same_nvda_and_python_nothing_is_replayed(self):
        self.both_need(KEPT)
        other = self.installed('another-nvda', KEPT, commit='5d92106f' * 5)
        code, out, err = self.compare()
        self.assertEqual((code, self.replays(), self.replayed_with(other)), (2, [], []), out + err)
        self.assertIn(KEPT, err)
        self.assertIn('--bundle', err)

    def test_a_bundle_named_by_hand_serves_both_sides_and_another_nvda_is_said(self):
        self.both_need(KEPT)
        installed = self.installed('whole', KEPT)
        named = self.bundle_at(os.path.join(self.d, 'built'), KEPT, commit='5d92106f' * 5)
        said = self.assertEnds(0, self.compare('--bundle', named))
        self.assertEqual((self.replayed_with(named), self.replayed_with(installed), self.replayed_with(self.bundle)), (['base', 'base'], [], []))
        self.assertEqual(said.count(f'--bundle is of NVDA 5d92106f and Python 3.13.1, and the recorded bundle of {BUILD} in {self.home} is of NVDA 4bdd1e4c and Python 3.13.1'), 1, said)

    def test_a_bundle_named_by_hand_of_the_same_nvda_is_not_remarked_on(self):
        named = self.bundle_at(os.path.join(self.d, 'built'))
        said = self.assertEnds(0, self.compare('--bundle', named))
        self.assertEqual(self.replayed_with(named), ['base', 'base'])
        self.assertNotIn('--bundle is of', said)

    def test_a_bundle_named_by_hand_serves_where_the_recorded_one_is_gone(self):
        named = self.bundle_at(os.path.join(self.d, 'built'))
        shutil.rmtree(self.bundle)
        self.assertEnds(0, self.compare('--bundle', named))
        self.assertEqual(self.replayed_with(named), ['base', 'base'])

    def test_a_bundle_named_by_hand_that_lacks_a_needed_file_or_is_none_is_refused(self):
        self.both_need(KEPT)
        for named, words in ((self.bundle_at(os.path.join(self.d, 'built')), f'lacks 1 files that these trees need, such as {KEPT}'), (os.path.join(self.d, 'nowhere'), 'is no unpacked bundle')):
            code, out, err = self.compare('--bundle', named)
            self.assertEqual((code, self.replays()), (2, []), out + err)
            self.assertIn(words, err)

    def test_one_that_goes_or_is_rebuilt_as_it_is_taken_is_passed_over(self):
        home = os.path.join(self.d, '.local', 'share', 'a11ign')
        going, rebuilt, whole = (self.installed(name, KEPT, age=age) for name, age in (('going', 10), ('rebuilt', 20), ('whole', 30)))
        without = self.bundle_at(os.path.join(self.d, 'without'))      # what a rebuild left in the place of `rebuilt`
        recorded = self.bundle
        class Bundles:
            def take(self, of, build, find):
                folder = find(of, build)
                if folder == going: raise SystemExit('it went')
                if folder == rebuilt: return without, 'its hash'
                return (recorded, 'recorded') if of != os.path.join(home, 'whole') else (folder, 'whole')
        with mock.patch.dict(os.environ, {'HOME': self.d}):
            chosen, lines = cr.bundle_for(Bundles(), self.home, BUILD, {KEPT})
        self.assertEqual(chosen, (whole, 'whole'))
        self.assertIn(os.path.join(home, 'whole'), lines[0])

    def test_a_commits_keep_list_is_the_commits_and_a_tree_with_none_needs_nothing(self):
        self.assertIsNone(cr.keep_list_of('HEAD', self.base))
        self.assertIsNone(cr.keep_list_of(self.base, self.base))
        self.needs(self.base, KEPT)
        for args in (('add', '.'), ('-c', 'user.name=t', '-c', 'user.email=t@t', 'commit', '-qm', 'k')): subprocess.run(['git', '-C', self.base, *args], check=True)
        self.needs(self.base, 'nvda-src/later.py')
        self.assertIn(KEPT, cr.keep_list_of('HEAD', self.base))
        self.assertIn('later.py', cr.keep_list_of(os.path.join(self.base, 'emu'), self.base))      # a folder of a checkout: the checkout's list, as it is
        self.assertEqual(cr.bundle_store.needed_by(None, True), set())


class WholePass(Host):
    """A11-1034: a whole pass is refused before anything is read or asked for."""
    def refused(self, *args, recordings=('--recordings', 'pass-1')):
        done = subprocess.run([sys.executable, SCRIPT, self.base, self.other, *recordings, *args], capture_output=True, text=True, env=self.environ())
        self.assertEqual(done.returncode, 2, done.stdout + done.stderr)
        self.assertEqual((done.stdout, self.replays(), self.asks()), ('', [], []))
        self.assertFalse(os.path.exists(os.path.join(self.d, '.local', 'share', 'a11ign', 'replay-bundles')))
        return done.stderr

    def current(self):
        current = os.path.join(self.home, 'recordings', 'current'); os.makedirs(os.path.dirname(current)); os.symlink(self.pass_, current)

    def test_no_recordings_and_a_whole_pass_however_it_is_named_are_refused(self):
        self.current(); os.remove(self.only)
        for recordings in ((), ('--recordings', 'pass-1'), ('--recordings', self.pass_), ('--recordings', 'pass-1:18001,18002'), ('--recordings', 'pass-1:18002', '--recordings', 'pass-1:18001'),
                           ('--recordings', 'pass-1:18001', '--recordings', 'pass-1'),
                           ('--recordings', 'pass-1', '--recordings', 'pass-1:18001')):
            with self.subTest(recordings):
                err = self.refused(recordings=recordings)
                self.assertIn('this is a whole pass (2 pages, 2 recordings)', err)
                for told in ('Name the pages: --recordings pass-1:<port>,<port>', '--changed', '--whole "<why>"'): self.assertIn(told, err)

    def test_no_recordings_is_refused_though_current_is_a_reading_of_a_few_pages(self):
        self.current()
        self.assertIn('this is a whole pass', self.refused(recordings=()))

    def test_a_pass_that_is_not_among_the_readings_is_named_by_its_path(self):
        os.remove(self.only)
        moved = os.path.join(self.d, 'elsewhere'); os.rename(self.pass_, moved)
        self.assertIn(f'--recordings {moved}:<port>,<port>', self.refused(recordings=('--recordings', moved)))

    def test_a_reading_of_a_few_pages_and_some_of_a_passs_pages_run(self):
        out = self.assertEnds(0, self.compare())
        self.assertIn('pages: 2;', out)
        self.assertNotIn('pages asked for', out)
        os.remove(self.only)
        done = subprocess.run([sys.executable, SCRIPT, self.base, self.other, '--recordings', 'pass-1:18001'], capture_output=True, text=True, env=self.environ())
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn('1 pages asked for, in 1 of the 2 recordings, each replayed from its own rows\n', done.stdout)
        self.assertNotIn('whole pass', done.stdout)

    def test_a_broken_batch_that_no_named_page_is_in_stops_nothing(self):
        os.remove(self.only)
        self.recording(18003, 1)
        self.rows(os.path.join(self.pass_, BUILD, 'batches', 'pages-18003', 'recording-9.jsonl.gz'), [{'k': 'meta'}, {'k': 'ready', 'body': {'t': 9}}])
        done = subprocess.run([sys.executable, SCRIPT, self.base, self.other, '--recordings', 'pass-1:18001'], capture_output=True, text=True, env=self.environ())
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)

    def test_named_pages_that_are_in_every_recording_are_told_and_not_refused(self):
        other = self.recording(18003, 1)
        done = subprocess.run([sys.executable, SCRIPT, self.base, self.other, '--recordings', 'pass-1:18001,18002'], capture_output=True, text=True, env=self.environ())
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn('2 pages asked for, in 2 of the 3 recordings, each replayed from its own rows\n', done.stdout)
        os.remove(other); shutil.rmtree(os.path.dirname(other))
        done = subprocess.run([sys.executable, SCRIPT, self.base, self.other, '--recordings', 'pass-1:18001,18002'], capture_output=True, text=True, env=self.environ())
        self.assertIn('2 pages asked for, in 2 of the 2 recordings, each replayed from its own rows\n', done.stdout)

    def test_whole_with_a_reason_runs_and_says_it_before_the_replays_and_beside_the_counts(self):
        self.current(); os.remove(self.only)
        done = subprocess.run([sys.executable, SCRIPT, self.base, self.other, '--whole', ' the batch of 12-27 '], capture_output=True, text=True, env=self.environ())
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn('budget run', self.asks())      # it started itself again under a lease, with the reason
        lines = done.stdout.splitlines()
        self.assertEqual([n for n, line in enumerate(lines) if line == 'whole pass: the batch of 12-27'], [0, len(lines) - 1])
        self.assertIn('pages: 2;', lines[-2])
        self.assertIn('answers to replay', lines[1])

    def test_whole_with_no_reason_is_refused(self):
        for args in (('--whole', ''), ('--whole', '  ')):
            with self.subTest(args): self.assertIn('--whole needs the reason', self.refused(*args))
        self.assertIn('expected one argument', self.refused('--whole'))


class What(Host):
    def test_only_the_recordings_of_the_ports_asked_for_are_replayed(self):
        out = io.StringIO()
        with mock.patch.dict(os.environ, {'DEV_LOOP_HOME': self.home}), contextlib.redirect_stdout(out):
            self.assertEqual([r.ports for r in cr.recordings_of(['pass-1:18001'])], [(18001,)])
            self.assertEqual([r.ports for r in cr.recordings_of([self.pass_])], [(18002,), (18001,)])

    def test_of_a_recording_with_several_pages_only_the_one_asked_for_is_replayed(self):
        path = self.recordings[18001]
        self.rows(path, [{'k': 'meta'}, {'k': 'ready', 'body': {'t': 18001}}, *({'k': kind, 'body': {'page': page, 't': 18001, 'url': ADDRESS.format(port), **more}}
                  for page, port in ((0, 18001), (1, 18003)) for kind, more in (('snap', {}), ('page', {'e': 'closed'}))), {'k': 'drained', 'id': 1}])
        walked = [{'title': rp.WALK + ADDRESS.format(port), 'tests': [{'results': [{'parallelIndex': 0}]}]} for port in (18001, 18003)]
        rp.loop.write_json(os.path.join(os.path.dirname(path), 'report.json'), {'suites': [{'specs': walked}]})
        done = subprocess.run([sys.executable, SCRIPT, self.base, self.other, '--recordings', 'pass-1:18001'], capture_output=True, text=True, env=self.environ())
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        self.assertIn('pages-18001 ports 18001: same', done.stdout)
        self.assertIn('pages: 1; answers: 0 remembered, 1 replayed', done.stdout)

    def test_a_difference_names_the_units_by_port_with_no_address_and_no_page_text(self):
        self.behave(self.other, links=['one', 'inserted', 'two', 'three'], said=', and more', ends='tail')
        out = self.assertEnds(1, self.compare())
        self.assertIn('pages-18001 ports 18001: DIFFERS', out)
        self.assertIn('  port 18001: speech focus 1, links 2, sweep field counts\n', out)
        self.assertIn('  stats.ends\n', out)
        self.assertIn('0 same, 2 different, 0 failed', out)
        for secret in ('a-third-party', '127.0.0.1', WORDS, 'inserted'): self.assertNotIn(secret, out)

    def test_no_more_than_20_units_are_named_for_a_page(self):
        self.behave(self.other, links=[f'n{i}' for i in range(30)])
        out = self.assertEnds(1, self.compare())
        self.assertIn('links 20, and 11 more\n', out)

    def test_records_in_another_order_are_still_named(self):
        a = {'records': [{'kind': 'speech', 'page': 1}, {'kind': 'lost', 'page': 1}]}
        b = {'records': list(reversed(a['records']))}
        self.assertEqual(cr.differences(json.dumps(a), json.dumps(b)), ['  records: the same on each page, in another order'])

    def test_a_recording_without_the_runtimes_clock_is_refused_by_name(self):
        self.rows(self.recordings[18001], [{'k': 'ready', 'body': {'t': 18001}}, {'k': 'snap', 'body': {'t': 18001, 'url': ADDRESS.format(18001)}}])
        status, out, err = self.compare()
        self.assertEqual(status, 2, out + err)
        self.assertIn('pages-18001 ports 18001', err)
        self.assertEqual(self.replays(), [])

    def test_a_page_a_recording_did_not_read_to_its_end_is_named_and_a_run_with_no_whole_page_is_refused(self):
        def killed(port): self.rows(self.recordings[port], [{'k': 'meta'}, {'k': 'ready', 'body': {'t': port}}, {'k': 'snap', 'body': {'page': 0, 't': port, 'url': ADDRESS.format(port)}}])      # no drain, and its page was open
        killed(18001)
        out = self.assertEnds(0, self.compare())
        self.assertIn('left out, no whole page in the recording: 160.0.8195.19 pass-1 pages-18001 ports 18001\n', out)
        self.assertIn('1 same, 0 different, 0 failed; pages: 1;', out)
        killed(18002)
        status, out, err = self.compare()
        self.assertEqual(status, 2, out + err)
        self.assertIn('there is no whole page to replay', err)
        named = subprocess.run([sys.executable, SCRIPT, self.base, self.other, '--recordings', 'pass-1:18001'], capture_output=True, text=True, env=self.environ())
        self.assertEqual(named.returncode, 2, named.stdout + named.stderr)
        self.assertIn('hold no whole page on port 18001', named.stderr)

    def test_a_page_no_recording_holds_and_a_side_that_is_neither_folder_nor_commit_are_refused(self):
        for args in (('--recordings', 'pass-1:18099'),):
            self.assertEnds(2, self.compare(*args))
        self.base = 'no-such-commit'
        self.assertEnds(2, self.compare())


if __name__ == '__main__': unittest.main()
