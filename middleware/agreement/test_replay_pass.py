"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_replay_pass.py'   (from the repository root)

A11-646: the parts of a replay pass that are not NVDA and not a browser: what the capture side is and when a replay is refused, which recording is which worker's, how a replayed pass is built from its replays, and the
equality check that says whether a replay is the same measure as a reading. The report that is made again from records is tested where it is written (replay_report.test.ts)."""
import contextlib, gzip, io, json, os, sys, tempfile, unittest
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import replay_pass as rp

BUILD = '160.0.8195.19'


def write(path, text=''):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f: f.write(text)
    return path


def write_json(path, value): return write(path, json.dumps(value))


def tree(root, **changes):
    """A working tree with every kind of file: the capture side's, the predictor's, tests and what is installed. `changes` replace a file's text, by its path with `__` for `/`."""
    files = {'runtime/main.py': 'main', 'runtime/cdp.py': 'cdp', 'runtime/axtree.py': 'axtree', 'runtime/roles.json': '{}', 'runtime/predict.py': 'predict', 'runtime/sweeper.py': 'sweeper', 'runtime/flags.py': 'flags',
             'runtime/replay.py': 'replay', 'runtime/test_main.py': 'a test', 'runtime/fixtures/x.jsonl': 'a fixture', 'src/reporter.ts': 'reporter', 'src/format.test.ts': 'a test', 'sample-suite/tests/walk.spec.ts': 'walk',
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
        for path in ('runtime__predict.py', 'runtime__sweeper.py', 'runtime__flags.py', 'runtime__replay.py', 'runtime__test_main.py', 'runtime__fixtures__x.jsonl', 'src__format.test.ts', 'sample-suite__node_modules__x__index.js',
                     'sample-suite__package-lock.json', 'bundle__test_bundle.py', 'agreement__measure.py'):
            with self.subTest(path): self.assertEqual(self.fingerprint(**{path: 'changed'})['capture'], base)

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
            write(os.path.join(root, 'runtime', 'predict.py'), 'a better predictor')
            self.assertEqual(rp.refusal(rp.read_index(readings), root), [])

    def test_a_capture_change_is_refused_with_the_files_that_changed_and_the_command_that_records_again(self):
        with tempfile.TemporaryDirectory() as d:
            root = tree(os.path.join(d, 'tree')); readings = self.readings(d, root)
            write(os.path.join(root, 'runtime', 'cdp.py'), 'another cdp'); write(os.path.join(root, 'runtime', 'incremental.py'), 'new')
            err = io.StringIO()
            with contextlib.redirect_stderr(err): code = rp.refuse_command(readings, '/out', root)
            self.assertEqual(code, 1)
            self.assertIn('changed: runtime/cdp.py, runtime/incremental.py', err.getvalue())
            self.assertIn('re-record: dev_loop.sh /out --record', err.getvalue())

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
        os.makedirs(os.path.join(d, 'home', 'cache', BUILD, '0.0.0-linux-x64'))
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
        self.assertIn(('0.0.0-linux-x64', 'recording-11.jsonl.gz'), calls)
        self.assertIn(('rebuilt', ['records-0.json', 'replay-0.json', 'stats-0.json']), calls)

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
            subprocess.run(['sh', self.SCRIPT, out, '--recordings', os.path.join(tmp, 'readings')], env=env, capture_output=True, text=True, timeout=60)      # it ends at the scoring, which has no reading to score
            with open(log) as f: calls = f.read().splitlines()
        plans = os.path.join(os.path.realpath(out), 'replay-work', 'sweep-plans.json')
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
            write(os.path.join(bin_dir, tool_name), f'#!/bin/sh\necho "$@" >> {log}\nshift 4\n{hands_on}exec "$@"\n')
            os.chmod(os.path.join(bin_dir, tool_name), 0o755)
            env = {'PATH': f'{bin_dir}:/usr/bin:/bin', 'HOME': tmp, 'DEV_LOOP_HOME': tmp}
            done = subprocess.run(['sh', self.SCRIPT, os.path.join(tmp, 'out'), '--recordings', os.path.join(tmp, 'none')], env=env, capture_output=True, text=True, timeout=30)
            calls = []
            if os.path.exists(log):
                with open(log) as f: calls = f.read().splitlines()
            return done.returncode, calls, done.stderr

    def test_a_tool_that_hands_on_no_variable_runs_the_script_under_it_once(self):
        code, calls, err = self.run_under('atomaut', '')
        self.assertEqual((code, len(calls)), (2, 1), err)      # refused for its recordings, after exactly one level

    def test_a_tool_that_hands_on_the_jobs_variable_runs_it_once(self):
        code, calls, err = self.run_under('atomaut', 'ATOMAUT_BUDGET_JOBS=3; export ATOMAUT_BUDGET_JOBS\n')
        self.assertEqual((code, len(calls)), (2, 1), err)

    def test_the_older_tool_is_used_where_there_is_no_atomaut_and_runs_it_once(self):
        code, calls, err = self.run_under('agent-org', '')
        self.assertEqual((code, len(calls)), (2, 1), err)


if __name__ == '__main__': unittest.main()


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
            done = subprocess.run(['/bin/sh', script, os.path.join(tmp, 'out'), '--recordings', os.path.join(tmp, 'none')],
                                  env=env, capture_output=True, text=True, timeout=30)
            with open(log) as f: nests = len(f.read().splitlines())
        self.assertEqual(nests, 1, 'the budget wrapper must be entered once, then the script must run inside it')
        self.assertIn('no recordings at', done.stderr, 'inside the wrapper the script goes on to its own checks')


class TheReplayPoolSizeComesFromTheBudget(unittest.TestCase):
    """Without --jobs, `replay` sizes its pool from ATOMAUT_BUDGET_JOBS, the name atomaut budget run sets (v0.423 and later)."""

    def jobs_with(self, env):
        seen = {}
        with mock.patch.dict(os.environ, env, clear=False), \
             mock.patch.object(rp, 'replay_command', lambda readings, out, jobs, plans=None: seen.setdefault('jobs', jobs)):
            for k in [k for k in os.environ if k.endswith('BUDGET_JOBS') and k not in env]: os.environ.pop(k)
            rp.main(['replay', 'readings', 'out'])
        return seen['jobs']

    def test_the_budget_variable_sets_the_pool(self):
        self.assertEqual(self.jobs_with({'ATOMAUT_BUDGET_JOBS': '3'}), 3)

    def test_the_old_variable_name_is_not_read(self):
        self.assertNotEqual(self.jobs_with({'AGENT_ORG_BUDGET_JOBS': '777'}), 777)
