"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_replay_pass.py'   (from the repository root)

A11-646: the parts of a replay pass that are not NVDA and not a browser: what the capture side is and when a replay is refused, which recording is which worker's, how a replayed pass is built from its replays, and the
equality check that says whether a replay is the same measure as a reading. The report that is made again from records is tested where it is written (replay_report.test.ts)."""
import contextlib, gzip, io, json, os, shutil, subprocess, sys, tempfile, unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import quiet_monitoring  # noqa: E402,F401
import bundle_store
import replay_pass as rp
import only_pages as op
import test_only_pages as top

BUILD = '160.0.8195.19'
BUNDLE_OF_ONE = bundle_store.tree_hash({'VERSION': bundle_store.hashlib.sha256(b'one').hexdigest()})


def setUpModule():
    """`replay_command` takes each bundle into the store of bundle_store.py: not into this host's."""
    home = tempfile.TemporaryDirectory(); unittest.addModuleCleanup(home.cleanup)
    env = mock.patch.dict(os.environ, {'HOME': home.name}); env.start(); unittest.addModuleCleanup(env.stop)


def write(path, text=''):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f: f.write(text)
    return path


def write_json(path, value): return write(path, json.dumps(value))


def tree(root, **changes):
    """A working tree with every kind of file: the capture side's, the predictor's, tests and what is installed. `changes` replace a file's text, by its path with `__` for `/`."""
    files = {'runtime/main.py': 'main', 'runtime/cdp.py': 'cdp', 'runtime/axtree.py': 'axtree', 'runtime/roles.json': '{}', 'runtime/predictor/predictor.py': 'predict', 'runtime/sweeper.py': 'sweeper', 'runtime/flags.py': 'flags',
             'runtime/replay.py': 'replay', 'runtime/page_rows.py': 'cut', 'runtime/test_main.py': 'a test', 'runtime/fixtures/x.jsonl': 'a fixture', 'src/reporter.ts': 'reporter', 'src/format.test.ts': 'a test', 'sample-suite/tests/walk.spec.ts': 'walk',
             'sample-suite/node_modules/x/index.js': 'installed', 'sample-suite/package-lock.json': 'lock', 'bundle/build.sh': 'build', 'bundle/test_bundle.py': 'a test', 'pins.json': '{}', 'agreement/measure.py': 'measure',
             'results/dev-loop/rounds.txt': 'results/round-a\nresults/round-b secondary\n', 'results/round-a/held-out-pages.json': '{"sample":[]}', 'results/round-b/frozen-pages.json': '{"sample":[]}', 'results/round-b/held-out-pages.json': '{}'}
    files.update({k.replace('__', '/'): v for k, v in changes.items()})
    for path, text in files.items(): write(os.path.join(root, path), text)
    return root


class CaptureSide(unittest.TestCase):
    def fingerprint(self, **changes):
        with tempfile.TemporaryDirectory() as d: return rp.fingerprint(tree(d, **changes))

    def test_a_change_to_a_file_of_the_capture_side_changes_the_fingerprint(self):
        base = self.fingerprint()['capture']
        for path in ('runtime__main.py', 'runtime__cdp.py', 'runtime__roles.json', 'src__reporter.ts', 'sample-suite__tests__walk.spec.ts', 'bundle__build.sh', 'pins.json', 'results__dev-loop__rounds.txt',
                     'results__round-a__held-out-pages.json', 'results__round-b__frozen-pages.json'):
            with self.subTest(path): self.assertNotEqual(self.fingerprint(**{path: 'results/round-a\n' if path.endswith('rounds.txt') else 'changed'})['capture'], base)

    def test_a_change_to_the_predictor_side_or_a_test_or_what_is_installed_does_not(self):
        base = self.fingerprint()['capture']
        for path in ('runtime__predictor__predictor.py', 'runtime__sweeper.py', 'runtime__flags.py', 'runtime__replay.py', 'runtime__page_rows.py', 'runtime__test_main.py', 'runtime__fixtures__x.jsonl', 'src__format.test.ts', 'sample-suite__node_modules__x__index.js',
                     'sample-suite__package-lock.json', 'bundle__test_bundle.py', 'agreement__measure.py'):
            with self.subTest(path): self.assertEqual(self.fingerprint(**{path: 'changed'})['capture'], base)

    def test_the_playwright_add_on_beside_the_package_is_of_the_capture_side_and_its_tests_are_not(self):
        def fingerprint(**files):
            with tempfile.TemporaryDirectory() as d:
                for name, text in files.items(): write(os.path.join(d, 'foresay-playwright', 'src', name.replace('_', '.')), text)
                return rp.fingerprint(tree(os.path.join(d, 'middleware')))['capture']
        base = fingerprint(lists_ts='as it was')
        self.assertNotEqual(fingerprint(lists_ts='changed'), base)
        self.assertEqual(fingerprint(lists_ts='as it was', lists_test_ts='a test'), base)

    def test_the_off_screen_rule_is_of_the_capture_side_too(self):
        base = self.fingerprint()['capture']
        self.assertNotEqual(self.fingerprint(**{'runtime__predictor__off_screen.py': 'changed'})['capture'], base)      # page_dom.py asks it of a page's boxes (A11-1048)

    def test_a_round_is_read_from_its_frozen_pages_where_it_has_them_and_from_its_held_out_pages_else(self):
        files = self.fingerprint()['files']
        self.assertIn('results/round-b/frozen-pages.json', files); self.assertNotIn('results/round-b/held-out-pages.json', files)
        self.assertIn('results/round-a/held-out-pages.json', files)

    def test_a_new_file_of_the_capture_side_is_in_the_fingerprint_and_a_new_predictor_file_is_not(self):
        base = self.fingerprint()
        self.assertNotEqual(self.fingerprint(**{'runtime__incremental.py': 'new'})['capture'], base['capture'])
        self.assertEqual(self.fingerprint(**{'runtime__test_new.py': 'new'})['capture'], base['capture'])


class Refusal(unittest.TestCase):
    def readings(self, d, root):
        """A readings folder whose recordings were made at tree `root`."""
        found = rp.fingerprint(root)
        write_json(os.path.join(d, 'readings', rp.RECORDINGS), {'commit': 'abc', 'capture': found['capture'], 'captureFiles': found['files'], 'bind': '', 'builds': {BUILD: {'playwright': '1.66.0', 'batches': []}}})
        return os.path.join(d, 'readings')

    def test_a_tree_with_the_capture_side_of_the_recordings_is_not_refused(self):
        with tempfile.TemporaryDirectory() as d:
            root = tree(os.path.join(d, 'tree')); self.assertEqual(rp.refusal(rp.read_index(self.readings(d, root)), root), [])

    def test_a_predictor_change_is_not_refused(self):
        with tempfile.TemporaryDirectory() as d:
            root = tree(os.path.join(d, 'tree')); readings = self.readings(d, root)
            write(os.path.join(root, 'runtime', 'predictor', 'predictor.py'), 'a better predictor')
            self.assertEqual(rp.refusal(rp.read_index(readings), root), [])

    def test_a_capture_change_is_refused_with_the_files_that_changed_and_the_command_that_records_again(self):
        with tempfile.TemporaryDirectory() as d:
            root = tree(os.path.join(d, 'tree')); readings = self.readings(d, root)
            write(os.path.join(root, 'runtime', 'cdp.py'), 'another cdp'); write(os.path.join(root, 'runtime', 'incremental.py'), 'new')
            err = io.StringIO()
            with contextlib.redirect_stderr(err): code = rp.refuse_command(readings, '/out', root)
            self.assertEqual(code, 1)
            self.assertIn('changed: runtime/cdp.py, runtime/incremental.py', err.getvalue())
            self.assertIn('re-record: dev_loop.sh /out --only <pages> --record (or --full "<why>" --record for the whole set)', err.getvalue())

    def test_a_pass_that_was_not_recorded_is_refused_by_name(self):
        with tempfile.TemporaryDirectory() as d, self.assertRaisesRegex(SystemExit, 'was not read with dev_loop.sh --record'): rp.read_index(d)



def recording(path, t, rows=()):
    """A gzipped recording that was told at `t` (ms) that the browser was reached."""
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with gzip.open(path, 'wt', encoding='utf-8') as f:
        for row in ({'k': 'meta', 'v': 2}, {'k': 'ready', 'arrived': t / 1000, 'body': {'t': t}}, *rows): f.write(json.dumps(row) + '\n')
    return path


def records_of(path, t, extra=()):
    write_json(path, [*([] if t is None else [{'kind': 'start', 'what': 'tree-source', 't': t}]), *extra])


def first_page(t, url):
    """What a worker's records say of the first tree it was told (`navigation`), and the row of the recording that told it."""
    return {'kind': 'observe', 'what': 'navigation', 't': t, 'url': url}, {'k': 'snap', 'arrived': t / 1000, 'body': {'t': t, 'url': url}}


class Pairing(unittest.TestCase):
    def test_a_recording_is_the_worker_whose_tree_source_came_up_when_it_was_told_the_browser_was_reached(self):
        with tempfile.TemporaryDirectory() as d:
            recording(f'{d}/recording-901.jsonl.gz', 5000); recording(f'{d}/recording-902.jsonl.gz', 7000); recording(f'{d}/recording-903.jsonl.gz', 6000)
            records_of(f'{d}/records-0.json', 7000); records_of(f'{d}/records-1.json', 5000); records_of(f'{d}/records-2.json', 6000)
            self.assertEqual({w: os.path.basename(p) for w, p in rp.pair(d).items()}, {0: 'recording-902.jsonl.gz', 1: 'recording-901.jsonl.gz', 2: 'recording-903.jsonl.gz'})

    def test_a_worker_that_never_reached_a_browser_has_no_recording_and_needs_none(self):
        with tempfile.TemporaryDirectory() as d:
            recording(f'{d}/recording-1.jsonl.gz', 5000); records_of(f'{d}/records-0.json', 5000); records_of(f'{d}/records-1.json', None)
            self.assertEqual(list(rp.pair(d)), [0])

    def test_the_time_of_the_first_start_is_the_workers_when_its_browser_was_replaced(self):
        with tempfile.TemporaryDirectory() as d:
            recording(f'{d}/recording-1.jsonl.gz', 5000, [{'k': 'ready', 'arrived': 9, 'body': {'t': 9000}}])
            records_of(f'{d}/records-0.json', 5000, [{'kind': 'start', 'what': 'tree-source', 't': 9000}])
            self.assertEqual(list(rp.pair(d)), [0])

    def test_workers_reached_in_the_same_millisecond_are_told_apart_by_the_first_page_each_was_told(self):
        with tempfile.TemporaryDirectory() as d:
            (nav_a, snap_a), (nav_b, snap_b), (nav_c, snap_c) = first_page(5300, 'http://h:1/'), first_page(5300, 'http://h:2/'), first_page(5310, 'http://h:3/')
            recording(f'{d}/recording-1.jsonl.gz', 5000, [snap_c]); recording(f'{d}/recording-2.jsonl.gz', 5000, [snap_a]); recording(f'{d}/recording-3.jsonl.gz', 5000, [snap_b])
            records_of(f'{d}/records-0.json', 5000, [nav_a]); records_of(f'{d}/records-1.json', 5000, [nav_b]); records_of(f'{d}/records-2.json', 5000, [nav_c])
            self.assertEqual({w: os.path.basename(p) for w, p in rp.pair(d).items()}, {0: 'recording-2.jsonl.gz', 1: 'recording-3.jsonl.gz', 2: 'recording-1.jsonl.gz'})

    def test_a_worker_with_no_recording_stops_the_pass(self):
        with tempfile.TemporaryDirectory() as d:
            recording(f'{d}/recording-1.jsonl.gz', 5000); records_of(f'{d}/records-0.json', 5000); records_of(f'{d}/records-1.json', 6000)
            with self.assertRaisesRegex(ValueError, r'workers \[1\] of .* have no recording'): rp.pair(d)

    def test_a_recording_that_belongs_to_no_worker_stops_the_pass(self):
        with tempfile.TemporaryDirectory() as d:
            recording(f'{d}/recording-1.jsonl.gz', 5000); recording(f'{d}/recording-2.jsonl.gz', 6000); records_of(f'{d}/records-0.json', 5000)
            with self.assertRaisesRegex(ValueError, r"recordings \['recording-2.jsonl.gz'\] of .* belong to no worker"): rp.pair(d)

    def test_two_recordings_that_began_alike_stop_the_pass(self):
        with tempfile.TemporaryDirectory() as d:
            recording(f'{d}/recording-1.jsonl.gz', 5000); recording(f'{d}/recording-2.jsonl.gz', 5000); records_of(f'{d}/records-0.json', 5000)
            with self.assertRaisesRegex(ValueError, 'recordings that began alike'): rp.pair(d)

    def test_two_workers_that_began_alike_stop_the_pass(self):
        with tempfile.TemporaryDirectory() as d:
            recording(f'{d}/recording-1.jsonl.gz', 5000); records_of(f'{d}/records-0.json', 5000); records_of(f'{d}/records-1.json', 5000)
            with self.assertRaisesRegex(ValueError, 'two workers .* began alike'): rp.pair(d)

    def test_a_recording_that_was_never_told_the_browser_was_reached_is_no_worker_s(self):
        with tempfile.TemporaryDirectory() as d:
            path = f'{d}/recording-1.jsonl.gz'
            with gzip.open(path, 'wt') as f: f.write(json.dumps({'k': 'meta', 'v': 2}) + '\n')
            with self.assertRaisesRegex(ValueError, 'never told that the browser was reached'): rp.pair(d)


def scored(root, round_name='frozen-pages', misses=(), figure=None, rates=None):
    """The files of a scored pass that the equality check reads: its figure and, under scored/<round>/, the units."""
    write_json(os.path.join(root, 'dev-figure.json'), figure or {'readings': [{'agreed': 90, 'units': 100}]})
    held = os.path.join(root, 'scored', round_name, 'held-out', BUILD, 'devtools-linux')
    write_json(os.path.join(held, 'misses.json'), {'status': {}, 'units': {}, 'misses': list(misses)})
    write_json(os.path.join(held, 'rates.json'), rates or {'headline': {'agreed': 90, 'units': 100}})
    write(os.path.join(root, 'scored', round_name, 'bars.txt'), 'bars\n')
    return root


def miss(address='http://capture-host:18100/', channel='stops', i=0, cause='unexplained', predicted='A, link'):
    return {'address': address, 'channel': channel, 'i': i, 'expected': 'B, link', 'predicted': predicted, 'measureClass': cause, 'cause': cause}


class Equality(unittest.TestCase):
    def test_two_passes_with_the_same_figure_and_units_are_equal(self):
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(rp.equal_command(scored(f'{d}/live', misses=[miss(), miss(i=1)]), scored(f'{d}/replay', misses=[miss(), miss(i=1)])), [])

    def test_a_unit_that_one_pass_misses_and_the_other_agrees_on_is_named_with_its_round_page_and_class_on_each_side(self):
        with tempfile.TemporaryDirectory() as d:
            lines = rp.equal_command(scored(f'{d}/live', misses=[miss(), miss(i=1)]), scored(f'{d}/replay', misses=[miss()]))
        self.assertIn('scored/frozen-pages/held-out/160.0.8195.19/devtools-linux/misses.json differs', lines)
        self.assertIn("  round frozen-pages: http://capture-host:18100/ stops #1: live unexplained/unexplained, replay agreed", lines)

    def test_a_unit_that_is_in_another_class_or_was_predicted_otherwise_is_named(self):
        with tempfile.TemporaryDirectory() as d:
            lines = rp.equal_command(scored(f'{d}/live', misses=[miss(cause='unexplained')]), scored(f'{d}/replay', misses=[miss(cause='tab-order', predicted='C, link')]))
        unit = next(line for line in lines if line.startswith('  round'))
        self.assertIn('live unexplained/unexplained, replay tab-order/tab-order', unit)
        self.assertIn("live predicted 'A, link'", unit); self.assertIn("replay predicted 'C, link'", unit)

    def test_a_figure_that_differs_is_named(self):
        with tempfile.TemporaryDirectory() as d:
            lines = rp.equal_command(scored(f'{d}/live'), scored(f'{d}/replay', figure={'readings': [{'agreed': 89, 'units': 100}]}))
        self.assertEqual(lines, ['dev-figure.json differs'])

    def test_a_file_only_one_pass_has_is_named(self):
        with tempfile.TemporaryDirectory() as d:
            live = scored(f'{d}/live'); replay = scored(f'{d}/replay'); write(f'{d}/replay/scored/frozen-pages/extra.json', '{}')
            self.assertEqual(rp.equal_command(live, replay), ['scored/frozen-pages/extra.json is in the replay only'])

    def test_a_file_that_is_not_json_is_compared_by_its_bytes(self):
        with tempfile.TemporaryDirectory() as d:
            live = scored(f'{d}/live'); replay = scored(f'{d}/replay'); write(f'{d}/replay/scored/frozen-pages/bars.txt', 'other bars\n')
            self.assertEqual(rp.equal_command(live, replay), ['scored/frozen-pages/bars.txt differs'])

    def test_the_command_exits_0_only_when_nothing_differs(self):
        with tempfile.TemporaryDirectory() as d:
            scored(f'{d}/live', misses=[miss()]); scored(f'{d}/same', misses=[miss()]); scored(f'{d}/other')
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual((rp.main(['equal', f'{d}/live', f'{d}/same']), rp.main(['equal', f'{d}/live', f'{d}/other'])), (0, 1))
            self.assertIn('equal: the figure and every unit', out.getvalue())


class Records(unittest.TestCase):
    def test_records_that_differ_only_in_the_time_they_took_are_equal(self):
        live = [{'kind': 'speech', 't': 1, 'ms': 12.5, 'text': 'a'}, {'kind': 'sweep', 't': 2, 'ms': 900, 'lists': {'links': ['x']}}]
        replayed = [{'kind': 'speech', 't': 1, 'ms': 13.1, 'text': 'a'}, {'kind': 'sweep', 't': 2, 'ms': 1200, 'lists': {'links': ['x']}}]
        self.assertEqual(rp.diff_records(live, replayed), [])

    def test_the_first_record_that_differs_is_named_with_its_fields(self):
        live = [{'kind': 'speech', 't': 1, 'text': 'a'}, {'kind': 'speech', 't': 2, 'text': 'b'}]
        lines = rp.diff_records(live, [live[0], {'kind': 'speech', 't': 2, 'text': 'c'}])
        self.assertEqual(len(lines), 1); self.assertTrue(lines[0].startswith('record 1 (speech): text differ'))
        self.assertIn('"b"', lines[0]); self.assertIn('"c"', lines[0])

    def test_a_record_that_is_missing_is_told_by_the_counts(self):
        self.assertEqual(rp.diff_records([{'kind': 'speech'}, {'kind': 'speech'}], [{'kind': 'speech'}])[0], '2 records of the run, 1 of the replay')

    def test_the_records_of_a_replay_py_out_file_are_compared_not_its_two_keys(self):
        """A11-841: `replay.py --out` writes {records, stats}, and the command compared the two names: any two such files were equal."""
        with tempfile.TemporaryDirectory() as d:
            record = {'kind': 'speech', 'text': 'a'}
            for name, held in (('live', [record]), ('same', {'records': [record], 'stats': {}}), ('other', {'records': [{**record, 'text': 'b'}], 'stats': {}})):
                with open(f'{d}/{name}.json', 'w', encoding='utf-8') as f: json.dump(held, f)
            with contextlib.redirect_stdout(io.StringIO()) as out:
                self.assertEqual([rp.main(['diff-records', f'{d}/{a}.json', f'{d}/{b}.json']) for a, b in (('live', 'same'), ('same', 'other'), ('live', 'other'))], [0, 1, 1])
            self.assertIn('record 0 (speech): text differ', out.getvalue())

    def test_a_file_that_holds_no_list_of_records_is_refused(self):
        with tempfile.TemporaryDirectory() as d:
            with open(f'{d}/stats.json', 'w', encoding='utf-8') as f: json.dump({'drained': 1}, f)
            with self.assertRaisesRegex(SystemExit, 'no list of records'): rp.main(['diff-records', f'{d}/stats.json', f'{d}/stats.json'])


class ReplayEnvironment(unittest.TestCase):
    """A11-809: a replay sweeps again, so it needs the step plans the recorded reading had, and no other run's."""
    def test_the_plans_kept_with_the_recordings_are_the_ones_replayed_under(self):
        with tempfile.TemporaryDirectory() as d:
            write_json(os.path.join(d, rp.SWEEP_PLANS), {})
            self.assertEqual(rp.replay_env('/bundle', d, {'AE_SWEEP_PLANS': '/another'})['AE_SWEEP_PLANS'], os.path.join(d, rp.SWEEP_PLANS))

    def test_the_plans_built_for_this_replay_are_taken_over_the_recorded_ones(self):
        with tempfile.TemporaryDirectory() as d:
            write_json(os.path.join(d, rp.SWEEP_PLANS), {}); built = write_json(os.path.join(d, 'built.json'), {})
            self.assertEqual(rp.replay_env('/bundle', d, {}, plans=built)['AE_SWEEP_PLANS'], built)

    def test_a_recording_that_kept_none_replays_with_none(self):
        with tempfile.TemporaryDirectory() as d: self.assertNotIn('AE_SWEEP_PLANS', rp.replay_env('/bundle', d, {'AE_SWEEP_PLANS': '/another'}))


class Replayed(unittest.TestCase):
    """A replay pass built from canned replays: the readings it hands the scorer, in the layout of a reading, with the address of this host out of the report."""
    def recorded(self, d, bind):
        readings = os.path.join(d, 'home', 'readings', 'pass-x'); batch = os.path.join(readings, BUILD, 'batches', 'pages-000')
        recording(f'{batch}/recording-11.jsonl.gz', 5000); records_of(f'{batch}/records-0.json', 5000)
        write_json(os.path.join(readings, BUILD, 'times.json'), {'reading': 'devtools-linux', 'startedAt': 'then'})
        write_json(os.path.join(readings, rp.RECORDINGS), {'commit': 'abc', 'capture': 'c', 'captureFiles': {}, 'bind': bind, 'builds': {BUILD: {'playwright': '1.66.0', 'batches': ['pages-000']}}})
        write(os.path.join(d, 'home', 'cache', BUILD, '0.0.0-linux-x64', 'VERSION'), 'one')
        return readings

    def run_replay(self, d, bind):
        readings = self.recorded(d, bind); out = os.path.join(d, 'out'); calls = []
        def replay_one(bundle, readings, path, to, plans):
            self.plans_given = plans
            calls.append((os.path.basename(bundle), os.path.basename(path)))
            write_json(to, {'records': [{'kind': 'speech', 't': 1}], 'stats': {'snapshots': 4}}); return to
        def rebuild_batch(batch, folder, to):
            calls.append(('rebuilt', sorted(os.listdir(folder))))
            write_json(os.path.join(to, 'report.json'), {'suites': [{'title': f'http://{bind or "capture-host"}:18100/'}]}); write_json(os.path.join(to, 'run.json'), {'workers': [], 'tests': 1})
        with mock.patch.object(rp, 'replay_one', replay_one), mock.patch.object(rp, 'rebuild_batch', rebuild_batch): rp.replay_command(readings, out, 2, '/built/plans.json')
        return out, calls

    def test_each_recording_is_replayed_with_the_bundle_of_its_build_and_its_records_and_totals_are_laid_beside_the_live_ones(self):
        with tempfile.TemporaryDirectory() as d: out, calls = self.run_replay(d, '')
        self.assertIn((BUNDLE_OF_ONE, 'recording-11.jsonl.gz'), calls)      # the entry of bundle_store.py, named by the bundle's hash
        self.assertIn(('rebuilt', ['records-0.json', 'replay-0.json', 'stats-0.json']), calls)

    def test_a_bundle_re_installed_after_the_first_replay_started_is_not_what_the_rest_run_with(self):
        with tempfile.TemporaryDirectory() as d:
            readings = self.recorded(d, ''); batch = os.path.join(readings, BUILD, 'batches', 'pages-000')
            recording(f'{batch}/recording-12.jsonl.gz', 6000); records_of(f'{batch}/records-1.json', 6000)
            bundle = os.path.join(d, 'home', 'cache', BUILD, '0.0.0-linux-x64')
            def install(said):
                shutil.rmtree(bundle, ignore_errors=True)
                python = write(os.path.join(bundle, 'python', 'bin', 'python3'), f'#!{sys.executable}\nimport json, sys\nwith open(sys.argv[-1], "w") as f: json.dump({{"records": [], "stats": {{"bundle": "{said}"}}}}, f)\n')
                os.chmod(python, 0o755)
            install('first')
            real, started, told = rp.replay_one, [], []
            def replay_one(*args):
                if started: install('second')
                started.append(args); return real(*args)
            def rebuild_batch(batch, folder, to):
                told.extend(rp.loop.load(os.path.join(folder, f'stats-{worker}.json'))['bundle'] for worker in (0, 1))
                write_json(os.path.join(to, 'report.json'), {'suites': []}); write_json(os.path.join(to, 'run.json'), {'workers': []})
            with mock.patch.object(rp, 'replay_one', replay_one), mock.patch.object(rp, 'rebuild_batch', rebuild_batch): rp.replay_command(readings, os.path.join(d, 'out'), 1)
        self.assertEqual(told, ['first', 'first'])

    def test_the_replayed_reading_has_a_report_a_run_and_the_times_of_the_live_one(self):
        with tempfile.TemporaryDirectory() as d:
            out, _ = self.run_replay(d, '')
            kept = os.path.join(out, 'replayed', BUILD)
            self.assertEqual(sorted(os.listdir(kept)), ['report.json', 'run.json', 'times.json'])
            self.assertEqual(rp.loop.load(os.path.join(kept, 'times.json'))['startedAt'], 'then')
            self.assertEqual(rp.loop.load(os.path.join(kept, 'run.json'))['tests'], 1)

    def test_the_address_of_this_host_is_in_no_file_of_the_replayed_reading(self):
        with tempfile.TemporaryDirectory() as d:
            out, _ = self.run_replay(d, '10.1.2.3')
            with open(os.path.join(out, 'replayed', BUILD, 'report.json')) as f: text = f.read()
        self.assertNotIn('10.1.2.3', text); self.assertIn('http://capture-host:18100/', text)

    def test_the_pass_is_marked_as_a_replay_with_its_recordings_and_its_times(self):
        with tempfile.TemporaryDirectory() as d:
            readings = self.recorded(d, ''); write_json(os.path.join(d, 'out', 'pass.json'), {'pass': '', 'wallSeconds': 20, 'scoreOnly': True})
            rp.finish_command(os.path.join(d, 'out'), readings, '95', '70')
            marked = rp.loop.load(os.path.join(d, 'out', 'pass.json'))
        self.assertEqual({k: marked[k] for k in ('replay', 'wallSeconds', 'replaySeconds', 'scoreSeconds', 'recordedAt', 'recordings')}, {'replay': True, 'wallSeconds': 95, 'replaySeconds': 70, 'scoreSeconds': 20, 'recordedAt': 'abc', 'recordings': readings})


class IndexOfARecordedPass(unittest.TestCase):
    def test_the_index_names_the_builds_batches_commit_capture_and_address_and_a_replay_reads_it_back(self):
        with tempfile.TemporaryDirectory() as d:
            for build in (BUILD, '159.0.8154.6'):
                for batch in ('pages-001', 'pages-000'): os.makedirs(os.path.join(d, build, 'batches', batch))
            root = tree(os.path.join(d, 'tree'))
            with mock.patch.object(rp, 'commit', lambda r=None: 'abc123'): index = rp.write_index(d, '10.1.2.3', [f'{BUILD}=1.66.0', '159.0.8154.6=1.65.2'], root)
            self.assertEqual(rp.read_index(d), index)
            self.assertEqual((index['commit'], index['bind'], index['capture'] == rp.fingerprint(root)['capture']), ('abc123', '10.1.2.3', True))
        self.assertEqual(index['builds'][BUILD], {'playwright': '1.66.0', 'batches': ['pages-000', 'pages-001']})


class TheScriptBuildsItsPlans(unittest.TestCase):
    """A11-869: replay_pass.sh makes the step plans again from the committed records and hands them to the replay. A stand-in python3 logs what it is asked, and writes the plans file where it is asked for one."""
    SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'replay_pass.sh')

    def test_the_plans_are_made_with_the_recorded_address_and_given_to_the_replay(self):
        import subprocess
        with tempfile.TemporaryDirectory() as tmp:
            log, out = os.path.join(tmp, 'calls.log'), os.path.join(tmp, 'out')
            stub = write(os.path.join(tmp, 'bin', 'python3'), f'#!/bin/sh\n[ "$1" = -c ] && exec {sys.executable} "$@"\necho "$@" >> {log}\n[ "$2" != sweep-plans ] || echo "{{}}" > "$4"\n')
            os.chmod(stub, 0o755)
            write_json(os.path.join(tmp, 'readings', rp.RECORDINGS), {'bind': '10.1.2.3', 'builds': {}})
            env = {'PATH': f'{tmp}/bin:/usr/bin:/bin', 'HOME': tmp, 'DEV_LOOP_HOME': tmp, 'ATOMAUT_BUDGET_JOBS': '2'}
            subprocess.run(['sh', self.SCRIPT, '--in-scope', out, '--full', 'after a batch', '--recordings', os.path.join(tmp, 'readings')], env=env, capture_output=True, text=True, timeout=60)      # it ends at the scoring, which has no reading to score
            with open(log) as f: calls = f.read().splitlines()
        plans = os.path.join(os.path.realpath(out) + '.unfinished', 'replay-work', 'sweep-plans.json')
        made = next(c for c in calls if ' sweep-plans ' in c); replayed = next(c for c in calls if ' replay ' in c)
        self.assertIn(f' {plans} ', made); self.assertIn('production-exam-5', made); self.assertNotIn('agreement-round-4', made); self.assertTrue(made.endswith('--bind 10.1.2.3'), made)
        self.assertTrue(replayed.endswith(f'--plans {plans}'), replayed)


class TheScriptUnderABudget(unittest.TestCase):
    """A11-740: replay_pass.sh ran itself again without end under `atomaut budget run` (it looked for the variable of the older tool): 1,078 processes. It re-executes under a budget once, whatever the tool hands on. The stand-in tool here only logs and runs the command, as the real one does."""
    SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'replay_pass.sh')

    def run_under(self, tool_name, hands_on):
        import subprocess
        with tempfile.TemporaryDirectory() as tmp:
            bin_dir, log = os.path.join(tmp, 'bin'), os.path.join(tmp, 'calls.log')
            write(os.path.join(bin_dir, tool_name), f'#!/bin/sh\necho "$@" >> {log}\nwhile [ "$1" != -- ]; do shift; done; shift\n{hands_on}exec "$@"\n')
            os.chmod(os.path.join(bin_dir, tool_name), 0o755)
            env = {'PATH': f'{bin_dir}:/usr/bin:/bin', 'HOME': tmp, 'DEV_LOOP_HOME': tmp}
            done = subprocess.run(['sh', self.SCRIPT, os.path.join(tmp, 'out'), '--full', 'after a batch', '--recordings', os.path.join(tmp, 'none')], env=env, capture_output=True, text=True, timeout=30)
            calls = []
            if os.path.exists(log):
                with open(log) as f: calls = f.read().splitlines()
            return done.returncode, calls, done.stderr

    def test_atomaut_is_asked_for_an_elastic_lease_with_no_number_of_jobs(self):
        _, calls, err = self.run_under('atomaut', '')
        self.assertTrue(calls[0].startswith('budget run --elastic --name=replay-pass -- sh '), (calls, err))

    def test_the_older_tool_is_not_told_elastic(self):
        _, calls, err = self.run_under('agent-org', '')
        self.assertTrue(calls[0].startswith('budget run --name=replay-pass -- sh '), (calls, err))

    def test_a_tool_that_hands_on_no_variable_runs_the_script_under_it_once(self):
        code, calls, err = self.run_under('atomaut', '')
        self.assertEqual((code, len(calls)), (2, 1), err)      # refused for its recordings, after exactly one level

    def test_a_tool_that_hands_on_the_jobs_variable_runs_it_once(self):
        code, calls, err = self.run_under('atomaut', 'ATOMAUT_BUDGET_JOBS=3; export ATOMAUT_BUDGET_JOBS\n')
        self.assertEqual((code, len(calls)), (2, 1), err)

    def test_the_older_tool_is_used_where_there_is_no_atomaut_and_runs_it_once(self):
        code, calls, err = self.run_under('agent-org', '')
        self.assertEqual((code, len(calls)), (2, 1), err)


class TheBudgetWrapperNestsOnce(unittest.TestCase):
    """replay_pass.sh re-launches itself under `agent-org budget run` only while ATOMAUT_BUDGET_JOBS is unset. atomaut v0.423 sets that
    name; a script that tested the old name (AGENT_ORG_BUDGET_JOBS) re-launched itself without end and fork-bombed the host (2026-12-20)."""

    STAND_IN = ('#!/bin/sh\n'
                '[ "$1" = budget ] || exit 9\n'
                'while [ "$1" != "--" ]; do shift; done; shift\n'
                'echo nest >> "$NEST_LOG"\n'
                '[ "$(wc -l < "$NEST_LOG")" -gt 3 ] && exit 7\n'
                'ATOMAUT_BUDGET_JOBS=2 exec "$@"\n')

    def test_a_run_outside_the_budget_is_wrapped_exactly_once(self):
        import subprocess
        script = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'replay_pass.sh')
        with tempfile.TemporaryDirectory() as tmp:
            tool = write(os.path.join(tmp, 'bin', 'agent-org'), self.STAND_IN)
            os.chmod(tool, 0o755)
            log = os.path.join(tmp, 'nest.log')
            env = {k: v for k, v in os.environ.items() if not k.endswith('BUDGET_JOBS')}
            env.update(PATH=os.path.join(tmp, 'bin') + os.pathsep + env.get('PATH', ''), NEST_LOG=log)
            done = subprocess.run(['/bin/sh', script, os.path.join(tmp, 'out'), '--full', 'after a batch', '--recordings', os.path.join(tmp, 'none')],
                                  env=env, capture_output=True, text=True, timeout=30)
            with open(log) as f: nests = len(f.read().splitlines())
        self.assertEqual(nests, 1, 'the budget wrapper must be entered once, then the script must run inside it')
        self.assertIn('no recordings at', done.stderr, 'inside the wrapper the script goes on to its own checks')


class TheReplayPoolSizeComesFromTheBudget(unittest.TestCase):
    """Without --jobs, `replay` sizes its pool from ATOMAUT_BUDGET_JOBS, the name atomaut budget run sets (v0.423 and later)."""

    def jobs_with(self, env):
        seen = {}
        with mock.patch.dict(os.environ, env, clear=False), \
             mock.patch.object(rp, 'replay_command', lambda readings, out, jobs, plans=None, only=None, ask=None, hold=None: seen.setdefault('jobs', jobs)):
            for k in [k for k in os.environ if k.endswith('BUDGET_JOBS') and k not in env]: os.environ.pop(k)
            rp.main(['replay', 'readings', 'out'])
        return seen['jobs']

    def test_the_budget_variable_sets_the_pool(self):
        self.assertEqual(self.jobs_with({'ATOMAUT_BUDGET_JOBS': '3'}), 3)

    def test_the_old_variable_name_is_not_read(self):
        self.assertNotEqual(self.jobs_with({'AGENT_ORG_BUDGET_JOBS': '777'}), 777)


# ---- A11-876: a few pages out of a recording, and a whole set that says why

BIND = '10.1.2.3'
SCRIPT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'replay_pass.sh')


def walk_of(port, headings, worker, host=BIND):
    spec = top.walk(port, headings)
    spec['title'] = f'keyboard walk of http://{host}:{port}/'
    spec['tests'][0]['results'][0].update(parallelIndex=worker, startTime=f'1970-01-01T00:00:0{port - 18000}.000Z')      # ONE's test starts at 1000 ms, TWO's at 2000, GUARD's at 3000
    return spec


class ARecordedPass(top.Made):
    """The rounds of test_only_pages (18001 and 18002; 18003), recorded: each build's batches, each worker's pages given as [[ports of worker 0, ports of worker 1], ...] a batch, and the reading they joined into."""
    def recorded(self, layout=(([top.ONE, top.TWO],), ([top.GUARD],)), per_build=None, only=None, predicted=None):
        readings = os.path.join(self.root, 'dev-home', 'readings', 'pass-r')
        self.predicted = predicted or {}
        self.workers_of = {}
        for build in (top.A, top.B):
            write(os.path.join(self.root, 'dev-home', 'cache', build, '0.0.0-linux-x64', 'VERSION'), build)
            said = {}
            for n, workers in enumerate((per_build or {}).get(build, layout)):
                batch = os.path.join(readings, build, 'batches', f'pages-{n:03}')
                specs = []
                for worker, ports in enumerate(workers):
                    t = 1000 * (10 * n + worker + 1)
                    recording(f'{batch}/recording-{t}.jsonl.gz', t); records_of(f'{batch}/records-{worker}.json', t)
                    self.workers_of[build, f'recording-{t}.jsonl.gz'] = ports
                    specs += [walk_of(port, self.predicted.get(port, top.HEADINGS), worker) for port in ports]
                    said.update({port: top.HEADINGS for port in ports})
                write_json(os.path.join(batch, 'report.json'), {'config': {'version': '1.66.0'}, 'suites': [{'specs': specs}]})
            write_json(os.path.join(readings, build, 'report.json'), {'config': {'version': '1.66.0'}, 'suites': [{'specs': [walk_of(port, headings, 0, 'capture-host') for port, headings in said.items()]}]})
            write_json(os.path.join(readings, build, 'run.json'), {'workers': [], 'tests': len(said)})
            write_json(os.path.join(readings, build, 'times.json'), {'reading': 'devtools-linux', 'set': 'held-out', 'chromium': build, 'run': 1})
        write_json(os.path.join(readings, rp.RECORDINGS), {'commit': rp.commit(), 'capture': 'c', 'captureFiles': {}, 'bind': BIND, 'builds': {b: {'playwright': '1', 'batches': []} for b in (top.A, top.B)}})
        if only: write(os.path.join(readings, rp.ONLY), only + '\n')
        return readings

    def replay(self, readings, only=None, out='replay', cut=None):
        """Replays with stand-ins for NVDA and for replay_report.mjs, which hands back every test of the batch: what was not replayed is dropped by the code under test. `cut`: {(build, recording): the cut replay.py says of it}."""
        out = os.path.join(self.root, out); replayed = []
        def replay_one(bundle, readings, path, to, plans):
            replayed.append((path.split(os.sep)[-4], os.path.basename(path)))
            told = (cut or {}).get(replayed[-1])
            write_json(to, {'records': [], 'stats': {}, **({'cut': told} if told else {})}); return to
        def rebuild_batch(batch, folder, to):
            ran = os.path.join(batch, 'run.json')
            write_json(os.path.join(to, 'report.json'), rp.loop.load(os.path.join(batch, 'report.json'))); write_json(os.path.join(to, 'run.json'), rp.loop.load(ran) if os.path.exists(ran) else {'workers': [], 'tests': 1})
        with mock.patch.object(rp, 'replay_one', replay_one), mock.patch.object(rp, 'rebuild_batch', rebuild_batch): rp.replay_command(readings, out, 1, only=only)
        return out, sorted(replayed)

    def ports_in(self, out, build):
        return sorted(int(spec['title'].rsplit(':', 1)[1].strip('/')) for spec in rp.specs_of({'suites': rp.loop.load(os.path.join(out, 'replayed', build, 'report.json'))['suites']}))


class TheLongestRecordingStartsFirst(unittest.TestCase):
    """A11-989: by the work the recording's own run did, not by the size of its file."""
    def tasks(self, d, batches):
        """Each of `batches` is its workers as (size of the recording, run.json's entry); a batch of None entries has no run.json. The tasks, named batch-worker."""
        tasks = []
        for n, workers in enumerate(batches):
            batch = os.path.join(d, f'pages-{n:03}')
            for worker, (size, _) in enumerate(workers): tasks.append((top.A, batch, worker, write(os.path.join(batch, f'recording-{worker}.jsonl.gz'), 'x' * size)))
            if any(told is not None for _, told in workers): write_json(os.path.join(batch, 'run.json'), {'workers': [told for _, told in workers]})
        return tasks

    def order(self, *batches):
        with tempfile.TemporaryDirectory() as d: return [f'{os.path.basename(batch)[-1]}-{worker}' for _, batch, worker, _ in rp.longest_first(self.tasks(d, batches))]

    def test_by_the_work_of_the_recorded_run_where_the_size_says_otherwise(self):
        self.assertEqual(self.order([(900, {'speechMs': 10, 'sweepMs': [1, 1]})], [(10, {'speechMs': 20, 'sweepMs': [300, 400]})], [(500, {'speechMs': 50, 'sweepMs': []})]), ['1-0', '2-0', '0-0'])

    def test_each_worker_of_a_batch_by_its_own_figure(self):
        self.assertEqual(self.order([(30, {'speechMs': 1, 'sweepMs': []}), (20, {'speechMs': 3, 'sweepMs': []}), (10, {'speechMs': 2, 'sweepMs': []})]), ['0-1', '0-2', '0-0'])

    def test_one_whose_work_is_not_known_goes_first_the_larger_before_the_smaller(self):
        self.assertEqual(self.order([(900, {'speechMs': 99, 'sweepMs': [99]})], [(10, None)], [(20, {'failure': 'killed'})], [(5, {'speechMs': 1})]), ['2-0', '1-0', '3-0', '0-0'])

    def test_with_no_figure_at_all_the_order_is_by_size(self):
        self.assertEqual(self.order([(10, None)], [(30, None)], [(20, None)]), ['1-0', '2-0', '0-0'])


class TheOrderAndTheWidthChangeNoResult(ARecordedPass):
    """A11-989: the replayed reading is the same files with the same content however the recordings are started."""
    def files(self, readings, out, jobs, ask=None):
        out = os.path.join(self.root, out)
        def replay_one(bundle, readings, path, to, plans):
            write_json(to, {'records': [{'of': os.path.basename(path)}], 'stats': {}}); return to
        def rebuild_batch(batch, folder, to):
            records = {name: rp.loop.load(os.path.join(folder, name)) for name in sorted(os.listdir(folder)) if name.startswith('records-')}
            write_json(os.path.join(to, 'report.json'), {**rp.loop.load(os.path.join(batch, 'report.json')), 'said': records}); write_json(os.path.join(to, 'run.json'), {'workers': [], 'tests': 1})
        with mock.patch.object(rp, 'replay_one', replay_one), mock.patch.object(rp, 'rebuild_batch', rebuild_batch), contextlib.redirect_stdout(io.StringIO()), mock.patch.object(rp.elastic_pool.time, 'sleep'): rp.replay_command(readings, out, jobs, ask=ask)
        kept = {}
        for folder, _, names in os.walk(os.path.join(out, 'replayed')):
            for name in names:
                with open(os.path.join(folder, name)) as f: kept[os.path.relpath(os.path.join(folder, name), out)] = f.read()
        return out, kept

    def test_the_same_files_for_two_orders_and_widths_and_only_an_asked_replay_keeps_what_it_asked(self):
        readings = self.recorded()
        plain, first = self.files(readings, 'one', 1)
        with mock.patch.object(rp, 'longest_first', lambda tasks: list(reversed(sorted(tasks)))): asked, second = self.files(readings, 'three', 3, ask=lambda running, most, last: 3)
        self.assertEqual(first, second); self.assertTrue(any('recording-' in text for text in first.values()), first)
        self.assertFalse(os.path.exists(os.path.join(plain, 'replay-work', rp.LEASE)))
        lease = rp.loop.load(os.path.join(asked, 'replay-work', rp.LEASE))
        self.assertEqual((lease['width'], lease['asks'][-1]['running'], lease['asks'][-1]['left']), (3, 0, rp.SCORING))

    def test_the_time_is_kept_against_the_mean_rounded_and_at_least_one_unless_the_width_never_changed(self):
        for mean, answer, said in ((6.6, 4, 7), (0.2, 4, 1), (6.6, 12, 12)):
            write_json(os.path.join(self.root, 'replay-work', rp.LEASE), {'width': 12, 'asks': [{'answer': answer}], 'meanUnderWay': mean})
            self.assertEqual(rp.mean_width(self.root), said)


class TheReplaysReturnTheirOutputs(unittest.TestCase):
    """A11-989: {task: output file} with or without a board; what was asked of one is a file in the work folder, not part of what is returned."""
    def test_the_outputs_by_task_and_the_lease_kept_only_where_the_board_was_asked(self):
        for ask in (None, lambda running, most, last: 1):
            with tempfile.TemporaryDirectory() as work, mock.patch.object(rp, 'replay_one', lambda bundle, readings, recording, to, plans: to), mock.patch.object(rp.elastic_pool.time, 'sleep'):
                outputs = rp.run_replays(1, work, [(top.A, '/readings/pages-000/', 0, 'recording.jsonl.gz')], {top.A: '/bundle'}, '/readings', ask=ask)
                self.assertEqual(outputs, {(top.A, '/readings/pages-000/', 0): os.path.join(work, top.A, 'pages-000', 'replay-0.json')})
                self.assertEqual(os.path.exists(os.path.join(work, rp.LEASE)), ask is not None)


class AHeldReplay(unittest.TestCase):
    """A11-1036: how long a replay was held is kept, with a board or without, so that its time is not recorded."""
    def test_the_lease_file_says_how_long_and_one_without_the_key_counts_as_none(self):
        looks = iter(['exam 8', None])
        with tempfile.TemporaryDirectory() as out, mock.patch.object(rp, 'replay_one', lambda bundle, readings, recording, to, plans: to), mock.patch.object(rp.elastic_pool, 'HELD_LOOK', 0.2):
            work = os.path.join(out, 'replay-work'); os.makedirs(work)
            with contextlib.redirect_stdout(io.StringIO()):
                rp.run_replays(1, work, [(top.A, '/readings/pages-000/', 0, 'recording.jsonl.gz')], {top.A: '/bundle'}, '/readings', hold=lambda: next(looks))
            self.assertEqual(rp.held_seconds(out), 1)      # rounded up: any hold at all counts
            write_json(os.path.join(work, rp.LEASE), {'width': 1, 'asks': [], 'meanUnderWay': 1})
            self.assertEqual(rp.held_seconds(out), 0)


class TheCommandAsksOnlyUnderALease(unittest.TestCase):
    def asked_with(self, env, *args):
        seen = {}
        with mock.patch.dict(os.environ, env, clear=True), mock.patch.object(rp.elastic_pool.shutil, 'which', lambda name, path=None: '/bin/atomaut'), \
             mock.patch.object(rp, 'replay_command', lambda readings, out, jobs, plans=None, only=None, ask=None, hold=None: seen.setdefault('ask', (ask, hold))):
            rp.main(['replay', 'readings', 'out', *args])
        ask, self.hold = seen['ask']
        return ask

    def test_a_smaller_number_of_jobs_given_by_hand_is_kept_and_the_leases_own_is_followed(self):
        self.assertIsNone(self.asked_with({'ATOMAUT_BUDGET_JOBS': '8'}, '--jobs', '1'))
        self.assertIs(self.asked_with({'ATOMAUT_BUDGET_JOBS': '8'}, '--jobs', '8'), rp.elastic_pool.share)

    def test_under_a_lease_the_board_is_asked_and_outside_one_it_is_not(self):
        self.assertIs(self.asked_with({'ATOMAUT_BUDGET_JOBS': '3'}), rp.elastic_pool.share)
        self.assertIsNone(self.asked_with({}))

    def test_the_replays_are_held_for_a_full_pass_or_an_exam_with_a_board_or_without(self):
        for env in ({}, {'ATOMAUT_BUDGET_JOBS': '3'}):
            self.asked_with(env)
            self.assertIs(self.hold, rp.reading_turn.alone_words)


class OnlyTheRecordingsThatHoldThePages(ARecordedPass):
    def test_the_size_of_a_replay_is_the_pages_and_recordings_it_replays_once_for_each_build(self):
        readings = self.recorded()
        self.assertEqual(rp.replay_size(readings), (6, 4))      # three pages in two recordings, in each of two builds
        self.assertEqual(rp.replay_size(readings, [top.ONE]), (4, 2))      # a recording is replayed whole: ONE's worker was tested on TWO too

    def test_with_one_worker_to_a_batch(self):
        readings = self.recorded()
        _, replayed = self.replay(readings, [top.ONE])
        self.assertEqual(replayed, [(top.B, 'recording-1000.jsonl.gz'), (top.A, 'recording-1000.jsonl.gz')] if top.B < top.A else [(top.A, 'recording-1000.jsonl.gz'), (top.B, 'recording-1000.jsonl.gz')])

    def test_with_several_workers_to_a_batch_the_others_are_not_replayed_and_their_tests_are_in_no_report(self):
        readings = self.recorded((([top.ONE], [top.TWO, top.GUARD]),))
        out, replayed = self.replay(readings, [top.TWO])
        self.assertEqual(sorted({name for _, name in replayed}), ['recording-2000.jsonl.gz'])
        for build in (top.A, top.B): self.assertEqual(self.ports_in(out, build), [top.TWO, top.GUARD])
        with open(os.path.join(out, 'replayed', rp.ONLY)) as f: self.assertEqual(f.read(), f'{top.TWO}\n')

    def test_a_page_of_another_host_on_the_same_port_is_not_the_page_asked_for(self):
        batch = os.path.join(self.root, 'batch')
        write_json(os.path.join(batch, 'report.json'), {'suites': [{'specs': [walk_of(top.ONE, [], 0, 'example.org'), walk_of(top.TWO, [], 1)]}]})
        self.assertEqual(rp.pages_of_workers(batch, BIND), {0: set(), 1: {top.TWO}})

    def test_a_page_the_recordings_do_not_hold_is_refused_by_name_before_anything_is_replayed(self):
        readings = self.recorded(((([top.ONE]),),))
        with mock.patch.object(rp, 'run_replays') as run, self.assertRaisesRegex(SystemExit, f'hold no page on port {top.TWO}'): rp.replay_command(readings, os.path.join(self.root, 'out'), 1, only=[top.ONE, top.TWO])
        run.assert_not_called()

    def test_the_recordings_of_an_only_reading_are_all_replayed_and_the_replayed_reading_is_marked(self):
        readings = self.recorded(only=str(top.ONE))
        out, replayed = self.replay(readings)
        self.assertEqual(len(replayed), 4)
        with open(os.path.join(out, 'replayed', rp.ONLY)) as f: self.assertEqual(f.read(), f'{top.ONE}\n')
        self.assertEqual(rp.only_recorded(readings), [top.ONE])

    def test_a_full_recording_s_replay_is_not_marked(self):
        out, replayed = self.replay(self.recorded())
        self.assertEqual((len(replayed), os.path.exists(os.path.join(out, 'replayed', rp.ONLY))), (4, False))


class ARecordingThatWasCut(ARecordedPass):
    """A11-970: the worker of ONE and TWO in build A was killed after ONE's page closed."""
    CUT = {(top.A, 'recording-1000.jsonl.gz'): {'closedAt': 2000, 'pages': 1, 'ports': [top.ONE]}}

    def cut_replay(self, readings, only=None, cut=None):
        said = io.StringIO()
        with contextlib.redirect_stdout(said): out, _ = self.replay(readings, only, cut=cut or self.CUT)
        return out, said.getvalue()

    def test_the_tests_that_started_at_or_after_the_cut_are_in_no_report_and_it_is_said(self):
        readings = self.recorded()
        out, said = self.cut_replay(readings)
        self.assertEqual((self.ports_in(out, top.A), self.ports_in(out, top.B)), ([top.ONE, top.GUARD], [top.ONE, top.TWO, top.GUARD]))
        self.assertRegex(said, rf'recording-1000\.jsonl\.gz was cut: replayed up to its last whole page \(1 pages\); left out: {top.TWO}\n')
        write_json(os.path.join(out, 'pass.json'), {})
        rp.finish_command(out, readings, '60', '50')
        self.assertEqual(rp.loop.load(os.path.join(out, 'pass.json'))['cut'], {top.A: [top.TWO], top.B: []})

    def test_a_test_that_began_before_the_runtime_saw_the_last_page_close_is_left_out_all_the_same(self):
        out, _ = self.cut_replay(self.recorded(), cut={(top.A, 'recording-1000.jsonl.gz'): {'closedAt': 2500, 'pages': 1, 'ports': [top.ONE]}})      # TWO's test began at 2000
        self.assertEqual(self.ports_in(out, top.A), [top.ONE, top.GUARD])

    def test_a_replay_of_whole_recordings_says_nothing_of_a_cut_and_drops_an_earlier_one_s(self):
        readings = self.recorded()
        self.cut_replay(readings)
        out, _ = self.replay(readings)
        self.assertFalse(os.path.exists(os.path.join(out, 'replayed', rp.CUT)))

    def test_a_page_that_no_build_holds_is_taken_off_the_list_and_none_left_is_refused(self):
        both = {**self.CUT, (top.B, 'recording-1000.jsonl.gz'): self.CUT[top.A, 'recording-1000.jsonl.gz']}
        out, _ = self.cut_replay(self.recorded(), cut=both)
        replayed = os.path.join(out, 'replayed')
        self.assertEqual(rp.still_held(replayed, [top.ONE, top.TWO]), [top.ONE])
        with self.assertRaisesRegex(SystemExit, 'no page asked for'): rp.still_held_command(replayed, [top.TWO])

    def killed(self, readings, *folders):
        for folder in folders: write_json(os.path.join(readings, top.A, folder, 'run.json'), {'workers': [{'failure': 'the runtime exited SIGKILL', 'startup': {}}], 'tests': 2})

    def test_a_reading_whose_runtime_was_killed_is_scored_to_the_cut_on_both_sides(self):
        readings = self.recorded()
        self.killed(readings, '', os.path.join('batches', 'pages-000'))
        out, _ = self.cut_replay(readings)
        op.score(out, os.path.join(out, 'replayed'), str(top.ONE), recordings=readings)
        result = rp.loop.load(os.path.join(out, 'only-pages.json'))
        self.assertEqual([(p['port'], sorted(p['builds'])) for p in result['asked']], [(top.ONE, sorted([top.A, top.B]))])
        self.assertEqual([(p['port'], sorted(p['builds'])) for p in result['guard']], [(top.TWO, [top.B]), (top.GUARD, sorted([top.A, top.B]))])      # TWO was cut from build A, on both sides
        self.assertEqual(rp.loop.load(os.path.join(readings, top.A, 'run.json'))['workers'][0]['failure'], 'the runtime exited SIGKILL')      # the recorded reading is left as it was

    def test_a_runtime_that_failed_with_its_recording_whole_is_still_told_of(self):
        readings = self.recorded()
        self.killed(readings, os.path.join('batches', 'pages-000'))
        out, _ = self.replay(readings)
        self.assertEqual(rp.loop.load(os.path.join(out, 'replayed', top.A, 'run.json'))['workers'][0]['failure'], 'the runtime exited SIGKILL')

    def test_an_asked_page_that_one_build_lost_is_compared_in_the_other(self):
        readings = self.recorded()
        out, _ = self.cut_replay(readings, [top.TWO])
        op.score(out, os.path.join(out, 'replayed'), str(top.TWO), recordings=readings)
        result = rp.loop.load(os.path.join(out, 'only-pages.json'))
        self.assertEqual([(p['port'], list(p['builds'])) for p in result['asked']], [(top.TWO, [top.B])])

    def test_a_recording_that_ends_early_is_still_paired(self):
        path = recording(os.path.join(self.root, 'recording-1.jsonl.gz'), 5000, [first_page(5300, 'u')[1]])
        with open(path, 'rb') as f: whole = f.read()
        with open(path, 'wb') as f: f.write(whole[:-8])      # no trailer, as a killed writer leaves it
        self.assertEqual(rp.recording_key(path), (5000, (5300, 'u')))
        records_of(os.path.join(self.root, 'records-0.json'), 5000, [first_page(5300, 'u')[0]])
        self.assertEqual(list(rp.pair(self.root)), [0])


class BeforeAndAfterOfAReplay(ARecordedPass):
    def report(self, readings, only, **more):
        out, _ = self.replay(readings, [only])
        op.score(out, os.path.join(out, 'replayed'), str(only), recordings=readings, **more)
        return out, rp.loop.load(os.path.join(out, 'only-pages.json'))

    def test_the_recorded_reading_is_before_and_the_other_pages_of_the_recording_are_the_guard(self):
        readings = self.recorded(predicted={top.ONE: [top.HEADINGS[0], top.HEADINGS[1], 'Wrong']})
        out, result = self.report(readings, top.ONE)
        rp.finish_command(out, readings, '60', '50')
        self.assertEqual(result['before']['readings'], readings)
        self.assertEqual([m['i'] for m in result['asked'][0]['builds'][top.A]['gained']], [2])
        self.assertEqual(([p['port'] for p in result['guard']], result['guardNotRead']), ([top.TWO], []))
        told = rp.loop.load(os.path.join(out, 'pass.json'))
        self.assertEqual({k: told[k] for k in ('only', 'replay', 'recordings', 'before', 'commit')}, {'only': str(top.ONE), 'replay': True, 'recordings': readings, 'before': readings, 'commit': rp.commit()})
        self.assertEqual([os.path.exists(os.path.join(out, name)) for name in ('only-pages.txt', 'dev-figure.json', 'scored')], [True, False, False])

    def test_a_guard_page_replayed_in_one_build_alone_is_compared_in_that_build_alone(self):
        readings = self.recorded((([top.ONE, top.TWO],),), per_build={top.B: (([top.ONE],), ([top.TWO],))})
        _, result = self.report(readings, top.ONE)
        self.assertEqual([(p['port'], list(p['builds'])) for p in result['guard']], [(top.TWO, [top.A])])
        self.assertEqual(result['guard'][0]['builds'][top.A]['gained'], [])

    def test_a_before_that_does_not_hold_a_page_asked_for_is_refused_by_name(self):
        readings = self.recorded()
        other = self.a_pass(predicted={top.TWO: None})
        with self.assertRaisesRegex(op.Refused, f'does not hold the page on port {top.TWO}'): op.replay_selection(str(top.TWO), readings, other)
        self.assertEqual(op.replay_selection(str(top.ONE), readings, other)[1], [top.ONE])

    def test_worst_is_chosen_from_the_last_full_pass_and_before_is_still_the_recorded_reading(self):
        readings = self.recorded()
        write_json(op.last_full_file(), {'out': self.a_pass(figure=top.figure_with([('c', {top.TWO: 3, top.ONE: 1})]))})
        code, out, err = self.cli('select', 'worst:1', '--replay', readings)
        self.assertEqual((code, out), (0, f'{top.TWO}\n'), err)
        self.assertEqual(op.replay_selection('worst:1', readings, None)[0]['out'], readings)

    def test_a_page_the_recorded_reading_does_not_hold_is_refused_when_the_pages_are_chosen(self):
        readings = self.recorded((([top.ONE],),))
        code, _, err = self.cli('select', str(top.TWO), '--replay', readings)
        self.assertEqual(code, 2); self.assertIn(f'does not hold the page on port {top.TWO}', err)

    def test_a_reading_that_was_not_recorded_is_refused_by_saying_so(self):
        readings = self.recorded(); os.remove(os.path.join(readings, rp.RECORDINGS))
        code, _, err = self.cli('select', str(top.ONE), '--replay', readings)
        self.assertEqual(code, 2); self.assertIn('was not read with dev_loop.sh --record', err)

    def test_an_out_dir_with_a_figure_is_refused_before_anything_is_replayed(self):
        readings = self.recorded(); write_json(os.path.join(self.root, 'full', 'dev-figure.json'), {})
        code, _, err = self.cli('select', str(top.ONE), '--replay', readings, '--out', os.path.join(self.root, 'full'))
        self.assertEqual(code, 2); self.assertIn('holds a pass with a figure', err)


class TheRecordedReadingIsNotMain(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup); self.root = d.name
        self.git('init', '-q', '-b', 'main')
        self.recorded = self.commit_of({'middleware/runtime/predictor/predictor.py': 'one', 'emu/a.py': 'one', 'middleware/agreement/measure.py': 'one', 'q3/test_a.py': 'one'})
        patch = mock.patch.object(op, 'HERE', self.root); patch.start(); self.addCleanup(patch.stop)

    def git(self, *args):
        return subprocess.run(['git', '-C', self.root, '-c', 'user.name=t', '-c', 'user.email=t@t', *args], capture_output=True, text=True, check=True).stdout.strip()

    def commit_of(self, files):
        for path, text in files.items(): write(os.path.join(self.root, path), text)
        self.git('add', '-A'); self.git('commit', '-qm', 'c')
        self.git('update-ref', 'refs/remotes/origin/main', 'HEAD')
        return self.git('rev-parse', 'HEAD')

    def test_a_predictor_file_that_main_changed_since_the_recording_is_named_with_the_remedy(self):
        self.commit_of({'middleware/runtime/predictor/predictor.py': 'two', 'emu/a.py': 'two'})
        (line,) = op.not_main_warnings(self.recorded)
        self.assertIn('(emu/a.py, middleware/runtime/predictor/predictor.py)', line); self.assertIn('from a checkout of main', line)

    def test_a_long_list_of_changed_files_is_cut_and_counted(self):
        self.commit_of({f'emu/{n}.py': 'new' for n in range(7)})
        self.assertIn('(emu/0.py, emu/1.py, emu/2.py, emu/3.py, emu/4.py and 2 more)', op.not_main_warnings(self.recorded)[0])

    def test_the_scoring_code_the_tests_and_this_branch_s_own_change_are_no_warning(self):
        self.commit_of({'middleware/agreement/measure.py': 'two', 'q3/test_a.py': 'two'})
        write(os.path.join(self.root, 'middleware/runtime/predictor/predictor.py'), 'the change under test')
        self.assertEqual(op.not_main_warnings(self.recorded), [])

    def test_a_commit_that_is_not_here_is_said_not_to_be_known(self):
        self.assertIn('cannot be told', op.not_main_warnings('0' * 40)[0])


class TheFormsOfTheScript(unittest.TestCase):
    """The script with a stand-in for every tool: python3 logs what it is asked, atomaut logs that a lease was asked for, and the scope the script starts itself again in is logged and does nothing. What runs in that scope is run here by its own form, `--in-scope` (A11-874)."""
    def run_script(self, *args, few=None, budgeted=True, in_scope=False, size='', mean=None, held='0'):
        with tempfile.TemporaryDirectory() as tmp:
            log, out = os.path.join(tmp, 'calls.log'), os.path.join(tmp, 'out')
            lease = 'mkdir -p "$3/replay-work"; echo "{}" > "$3/replay-work/lease.json"' if mean else ':'
            stubs = {'python3': f'case "$1" in -c|*/pass_scope.py) exec {sys.executable} "$@" ;; esac\nshift_path=$(basename "$1"); shift; echo "$shift_path $*" >> {log}\ncase "$shift_path $1" in "replay_pass.py replay") {lease} ;; "replay_pass.py mean-width") echo {mean or 0} ;; "replay_pass.py held-seconds") {held if held == "exit 1" else "echo " + held} ;; "only_pages.py select") echo 18527,18521 ;; "replay_pass.py only-recorded") echo 18001 ;; "replay_pass.py size") echo {size} ;; "replay_pass.py still-held") echo "$3" ;; esac\n',
                     'atomaut': f'echo lease >> {log}\n', 'systemd-run': f'case "$*" in *" true") exit 0 ;; esac\necho "scope $*" >> {log}\n',      # `true` is the script asking what systemd-run takes
                     # the scoring asks the kernel whether it is in the pass's scope, which it is not here: it and the table of units are logged and not run
                     'sh': f'case "$1" in */dev_loop.sh|*/units.sh) echo "$(basename "$1") $*" >> {log}; exit 0 ;; esac\nexec /bin/sh "$@"\n'}
            for name, body in stubs.items(): os.chmod(write(os.path.join(tmp, 'bin', name), '#!/bin/sh\n' + body), 0o755)
            write_json(os.path.join(tmp, 'readings', rp.RECORDINGS), {'bind': '', 'builds': {}})
            if few: write(os.path.join(tmp, 'readings', rp.ONLY), few)
            write(os.path.join(tmp, 'meminfo'), 'MemTotal: 67108864 kB\nMemAvailable: 20971520 kB\n')
            env = {'PATH': f'{tmp}/bin:/usr/bin:/bin', 'HOME': tmp, 'DEV_LOOP_HOME': tmp, 'MEMINFO': os.path.join(tmp, 'meminfo'), **({'ATOMAUT_BUDGET_JOBS': '2'} if budgeted else {})}
            done = subprocess.run(['sh', SCRIPT, *(['--in-scope'] if in_scope else []), out, *args, '--recordings', os.path.join(tmp, 'readings')], env=env, capture_output=True, text=True, timeout=60)
            calls = []
            if os.path.exists(log):
                with open(log) as f: calls = f.read().replace(os.path.realpath(tmp), 'TMP').replace(tmp, 'TMP').splitlines()
            return done.returncode, calls, done.stderr, os.path.exists(out)

    def assert_refused(self, says, *args, **more):
        code, calls, err, made = self.run_script(*args, budgeted=False, **more)
        self.assertEqual((code, calls, made), (2, [], False), err)
        self.assertIn(says, err)

    def test_with_no_form_the_forms_are_printed_and_no_lease_is_asked_for(self):
        self.assert_refused('replay_pass.sh <out> --full "<why>"')

    def test_an_empty_reason_is_refused(self):
        for reason in ('', '  '): self.assert_refused('--full takes the reason', '--full', reason)

    def test_an_option_is_not_taken_for_the_reason(self): self.assert_refused('--primary-only is an option', '--full', '--primary-only')

    def test_only_with_full_is_refused(self): self.assert_refused('give one', '--only', '18001', '--full', 'why')

    def test_the_recordings_of_an_only_reading_refuse_full(self): self.assert_refused('not the whole set', '--full', 'why', few='18001\n')

    def test_a_lease_is_asked_for_once_the_form_is_right(self):
        self.assertEqual(self.run_script('--only', '18001', budgeted=False)[1], ['reading_turn.py wait replay_pass.sh', 'lease'])

    def test_only_replays_and_scores_the_pages_and_the_full_scorer_is_not_run(self):
        code, calls, err, _ = self.run_script('--only', 'worst:2', in_scope=True)
        self.assertEqual(code, 0, err)
        by = {' '.join(c.split()[:2]): c for c in calls}
        self.assertEqual(by['only_pages.py select'], 'only_pages.py select worst:2 --replay TMP/readings --out TMP/out')      # the choice is checked against the real out dir
        self.assertTrue(by['replay_pass.py replay'].endswith('--only 18527,18521'), calls)
        self.assertEqual(by['only_pages.py score'], 'only_pages.py score TMP/out.unfinished --readings TMP/out.unfinished/replayed --only 18527,18521 --replay TMP/readings --final TMP/out')
        self.assertFalse(any(c.startswith('dev_loop.sh ') for c in calls), calls); self.assertNotIn('--full', by['replay_pass.py finish'])

    def test_a_replay_under_an_elastic_lease_keeps_its_time_against_the_recordings_under_way_on_the_mean(self):
        code, calls, err, _ = self.run_script('--only', '18001', in_scope=True, size='40 12', mean=7)      # 2 cores were leased at the start
        self.assertEqual(code, 0, err)
        self.assertTrue(any(c.startswith('pass_time.py record replay only --pages 40 --cores 7 --seconds ') for c in calls), calls)

    def test_a_replay_says_as_it_starts_how_long_it_should_take_and_keeps_what_it_took(self):
        code, calls, err, _ = self.run_script('--only', '18001', in_scope=True, size='20 1')      # a replay has no more at work than it has recordings, whatever is leased
        self.assertEqual(code, 0, err)
        said, replayed = (next(i for i, c in enumerate(calls) if c.startswith(start)) for start in ('pass_time.py say replay only --pages 20 --cores 1', 'replay_pass.py replay '))
        self.assertLess(said, replayed)
        self.assertTrue(any(c.startswith('pass_time.py record replay only --pages 20 --cores 1 --seconds ') for c in calls), calls)

    def test_a_replay_that_was_held_or_may_have_been_keeps_no_time(self):
        for held in ('3', 'exit 1'):
            code, calls, err, _ = self.run_script('--only', '18001', in_scope=True, size='40 12', mean=7, held=held)
            self.assertEqual(code, 0, err)
            self.assertFalse(any(c.startswith('pass_time.py record ') for c in calls), calls)

    def test_a_size_that_cannot_be_read_is_said_and_the_replay_goes_on(self):
        code, calls, err, _ = self.run_script('--only', '18001', in_scope=True, size='why it could not >&2; exit 1')
        self.assertEqual(code, 0, err)
        self.assertIn('why it could not', err)
        self.assertIn('how long this replay takes is not known', err)
        self.assertTrue(any(c.startswith('replay_pass.py replay ') for c in calls), calls)
        self.assertFalse(any(c.startswith('pass_time.py') for c in calls), calls)

    def test_before_is_handed_to_the_choice_and_to_the_scoring(self):
        _, calls, _, _ = self.run_script('--only', '18001', '--before', '/a/pass', in_scope=True)
        self.assertEqual(sum('--before /a/pass' in c for c in calls), 2, calls)

    def test_the_recordings_of_an_only_reading_need_no_flag_and_are_replayed_whole(self):
        code, calls, err, _ = self.run_script(few='18001\n', in_scope=True)
        self.assertEqual(code, 0, err)
        self.assertNotIn('--only', next(c for c in calls if c.startswith('replay_pass.py replay ')))
        self.assertTrue(any(c.startswith('only_pages.py score ') for c in calls), calls)

    def test_full_hands_its_reason_to_the_pass_file(self):
        code, calls, err, _ = self.run_script('--full', 'after the "tables" batch', in_scope=True)
        self.assertEqual(code, 0, err)
        self.assertTrue(next(c for c in calls if c.startswith('replay_pass.py finish ')).endswith('--full after the "tables" batch --final TMP/out'), calls)
        self.assertFalse(any(c.startswith('only_pages.py') for c in calls), calls)
        self.assertIn('--in-scope TMP/out.unfinished --score-only TMP/out.unfinished/replayed devtools-linux', next(c for c in calls if c.startswith('dev_loop.sh ')))

    def test_the_script_starts_itself_in_a_scope_with_the_callers_own_arguments(self):
        code, calls, err, _ = self.run_script('--only', '18001', '--before', '/a/pass')
        self.assertEqual(code, 0, err)
        self.assertEqual(len(calls), 1, calls)
        self.assertIn('--in-scope TMP/out --only 18001 --before /a/pass --recordings TMP/readings', calls[0])
        self.assertIn('MemoryHigh=12884901888', calls[0])
        self.assertIn('--slice-inherit', calls[0])


class TheReasonOfAWholeReplay(ARecordedPass):
    def test_the_reason_with_quotes_and_the_commit_are_in_pass_json(self):
        readings = self.recorded(); write_json(os.path.join(self.root, 'out', 'pass.json'), {'wallSeconds': 1})
        rp.main(['finish', os.path.join(self.root, 'out'), readings, '9', '7', '--full', 'after the "tables" batch'])
        told = rp.loop.load(os.path.join(self.root, 'out', 'pass.json'))
        self.assertEqual((told['full'], told['commit']), ('after the "tables" batch', rp.commit()))


if __name__ == '__main__': unittest.main()
