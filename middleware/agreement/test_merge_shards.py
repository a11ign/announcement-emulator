"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement   (from the repository root)"""
import json, os, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import merge_shards as ms
import round2_records as rr
import shard_pages

BUILD = '160.0.8195.19'


def report(*addresses, version='1.66.0'):
    return {'config': {'version': version}, 'suites': [{'title': 'corpus.spec.ts', 'specs': [{'title': f'keyboard walk of {a}', 'tests': [{'results': [{'status': 'passed', 'attachments': []}]}]} for a in addresses]}]}


def run(tests, lost=0, wall=1000, chromium=BUILD, **more):
    return {'label': 'x', 'wallMs': wall, 'drainMs': 5, 'workers': [{'startup': {'chromium': chromium, 'treeSource': 'devtools', 'agreement': 'ok'}, 'skippedSweeps': 0}], 'tests': tests, 'flags': 1, 'lostEvents': lost, 'recordsOutsideAnyTest': 0, **more}


def times(started, finished, n=1, reading='devtools-linux', chromium=BUILD): return {'reading': reading, 'set': 'held-out', 'chromium': chromium, 'run': n, 'startedAt': started, 'finishedAt': finished}


def lay(root, shard, rep, rn, tm, build=BUILD, n=1):
    folder = os.path.join(root, shard, 'held-out', build, f'devtools-{n}')
    os.makedirs(folder)
    for name, value in (('report.json', rep), ('run.json', rn), ('times.json', tm)):
        with open(os.path.join(folder, name), 'w') as f: json.dump(value, f)


def two_shards(root, **second):
    lay(root, 'shard-1', report('https://a.example/', 'https://c.example/'), run(2, lost=3), times('2026-12-15T20:00:00Z', '2026-12-15T20:20:00Z'))
    lay(root, 'shard-2', second.get('rep', report('https://b.example/')), second.get('run', run(1, lost=4, wall=1500)), second.get('times', times('2026-12-15T20:01:00Z', '2026-12-15T20:25:00Z')))


class Merged(unittest.TestCase):
    def merged(self, **second):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup)
        two_shards(d.name, **second)
        return ms.merge(d.name)[(BUILD, 'devtools-1')]

    def test_the_report_holds_every_pages_walk_and_the_playwright_version(self):
        rep, _, _ = self.merged()
        self.assertEqual(sorted(a for s in rep['suites'] for a in ms.merge_reports.specs(s)), ['https://a.example/', 'https://b.example/', 'https://c.example/'])
        self.assertEqual(rep['config']['version'], '1.66.0')

    def test_the_totals_are_summed_and_lost_events_among_them(self):
        _, rn, _ = self.merged()
        self.assertEqual((rn['tests'], rn['lostEvents'], rn['flags']), (3, 7, 2))

    def test_the_shards_ran_side_by_side_so_the_wall_time_is_the_longest_one_and_not_the_sum(self):
        _, rn, _ = self.merged()
        self.assertEqual(rn['wallMs'], 1500)

    def test_the_workers_are_all_kept(self):
        _, rn, _ = self.merged()
        self.assertEqual(len(rn['workers']), 2)

    def test_the_times_span_the_shards_and_count_them(self):
        _, _, tm = self.merged()
        self.assertEqual((tm['startedAt'], tm['finishedAt'], tm['shards']), ('2026-12-15T20:00:00Z', '2026-12-15T20:25:00Z', 2))
        self.assertEqual((tm['reading'], tm['chromium'], tm['run']), ('devtools-linux', BUILD, 1))

    def test_a_shard_that_failed_is_kept_as_a_failure_naming_it(self):
        _, rn, _ = self.merged(run=run(1, failure='runtime exited'))
        self.assertEqual(rn['failures'], [{'shard': 'shard-2', 'failure': 'runtime exited'}])

    def test_a_worker_that_failed_is_named_with_its_shard(self):
        bad = run(1); bad['workers'][0]['failure'] = 'did not boot'
        _, rn, _ = self.merged(run=bad)
        self.assertEqual(rn['failures'], [{'shard': 'shard-2', 'worker': 0, 'failure': 'did not boot'}])

    def test_with_no_failure_the_list_is_empty(self):
        _, rn, _ = self.merged()
        self.assertEqual(rn['failures'], [])

    def test_the_merged_folder_is_one_round2_records_reads_as_a_run(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup)
        two_shards(d.name)
        out = os.path.join(d.name, 'merged')
        shards_root = os.path.join(d.name, 'in'); os.makedirs(shards_root)
        for s in ('shard-1', 'shard-2'): os.rename(os.path.join(d.name, s), os.path.join(shards_root, s))
        ms.write(ms.merge(shards_root), out)
        entry = rr.run_entry(os.path.join(out, 'held-out', BUILD, 'devtools-1'), 'linux')
        self.assertEqual((entry['playwright'], entry['tests'], entry['lostEvents']['total']), ('1.66.0', 3, 7))
        self.assertEqual(entry['stops'], {})


class Refusals(unittest.TestCase):
    def setUp(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup); self.root = d.name

    def test_a_page_walked_by_two_shards_is_refused(self):
        two_shards(self.root, rep=report('https://a.example/'))
        with self.assertRaisesRegex(ValueError, 'is walked by'): ms.merge(self.root)

    def test_a_shard_that_lacks_a_run_is_refused_and_named(self):
        two_shards(self.root)
        lay(self.root, 'shard-1', report('https://a.example/'), run(1), times('2026-12-15T20:30:00Z', '2026-12-15T20:40:00Z', 2), n=2)
        with self.assertRaisesRegex(ValueError, 'devtools-2 has no run in shard shard-2'): ms.merge(self.root)

    def test_shards_of_different_chromium_builds_are_refused(self):
        two_shards(self.root, run=run(1, chromium='159.0.8154.6'), times=times('2026-12-15T20:01:00Z', '2026-12-15T20:25:00Z', chromium='159.0.8154.6'))
        with self.assertRaisesRegex(ValueError, 'disagree on the chromium'): ms.merge(self.root)

    def test_shards_whose_workers_ran_another_build_than_the_times_name_are_refused(self):
        two_shards(self.root, run=run(1, chromium='159.0.8154.6'))
        with self.assertRaisesRegex(ValueError, 'Chromium build the workers ran'): ms.merge(self.root)

    def test_shards_of_different_readings_are_refused(self):
        two_shards(self.root, times=times('2026-12-15T20:01:00Z', '2026-12-15T20:25:00Z', reading='devtools-macos'))
        with self.assertRaisesRegex(ValueError, 'disagree on the reading'): ms.merge(self.root)

    def test_shards_of_different_playwright_versions_are_refused(self):
        two_shards(self.root, rep=report('https://b.example/', version='1.65.2'))
        with self.assertRaisesRegex(ValueError, 'Playwright version'): ms.merge(self.root)

    def test_a_page_no_shard_walked_is_refused(self):
        two_shards(self.root)
        pages = os.path.join(self.root, 'pages.json')
        with open(pages, 'w') as f: json.dump({'sample': [{'address': u} for u in ('https://a.example/', 'https://b.example/', 'https://c.example/', 'https://d.example/')]}, f)
        with self.assertRaisesRegex(ValueError, 'no shard walked https://d.example/'): ms.merge(self.root, pages=pages)

    def test_every_page_walked_passes_the_pages_check(self):
        two_shards(self.root)
        pages = os.path.join(self.root, 'pages.json')
        with open(pages, 'w') as f: json.dump({'sample': [{'address': u} for u in ('https://a.example/', 'https://b.example/', 'https://c.example/')]}, f)
        self.assertEqual(list(ms.merge(self.root, pages=pages)), [(BUILD, 'devtools-1')])

    def test_fewer_shard_folders_than_asked_for_is_refused(self):
        two_shards(self.root)
        with self.assertRaisesRegex(ValueError, '2 shard folders .* 8 were asked for'): ms.merge(self.root, shards=8)

    def test_no_shard_at_all_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'no shard'): ms.merge(self.root)


class Totals(unittest.TestCase):
    def test_the_keys_no_shard_heard_are_added_up_and_counted_in_the_events_lost(self):
        """A11-1162: `unheardKeys` is the reporter's own count, beside the runtime's `lostEvents`; round2_records' total is both, as its causes are."""
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup)
        shards = os.path.join(d.name, 'in'); out = os.path.join(d.name, 'merged')
        for n, (address, unheard) in enumerate((('https://a.example/', 0), ('https://b.example/', 5)), 1):
            lay(shards, f'shard-{n}', report(address), {**run(n), 'unheardKeys': unheard, 'nearlySilentTests': n, 'browserNotReachedTests': 1, 'startedLateTests': 2}, times('2026-12-15T20:00:00Z', '2026-12-15T20:20:00Z'))
        merged = ms.merge(shards)
        _, rn, _ = merged[(BUILD, 'devtools-1')]
        self.assertEqual((rn['unheardKeys'], rn['nearlySilentTests'], rn['browserNotReachedTests'], rn['startedLateTests']), (5, 3, 2, 4))
        ms.write(merged, out)
        self.assertEqual(rr.run_entry(os.path.join(out, 'held-out', BUILD, 'devtools-1'), 'linux')['lostEvents']['total'], rn['lostEvents'] + 5)

    def test_a_total_no_shard_wrote_is_not_written_as_zero(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup)
        old = run(1); del old['lostEvents']
        lay(d.name, 'shard-1', report('https://a.example/'), old, times('2026-12-15T20:00:00Z', '2026-12-15T20:20:00Z'))
        lay(d.name, 'shard-2', report('https://b.example/'), {k: v for k, v in run(1).items() if k != 'lostEvents'}, times('2026-12-15T20:01:00Z', '2026-12-15T20:25:00Z'))
        _, rn, _ = ms.merge(d.name)[(BUILD, 'devtools-1')]
        self.assertNotIn('lostEvents', rn)
        self.assertEqual(rn['tests'], 2)

    def test_a_worker_with_no_chromium_build_is_a_refusal_and_not_a_type_error(self):
        d = tempfile.TemporaryDirectory(); self.addCleanup(d.cleanup)
        two_shards(d.name)
        bare = run(1); bare['workers'].append({'startup': {}})      # one worker of the shard says its build, one does not
        lay(d.name, 'shard-3', report('https://z.example/'), bare, times('2026-12-15T20:01:00Z', '2026-12-15T20:25:00Z'))
        with self.assertRaisesRegex(ValueError, 'Chromium build the workers ran'): ms.merge(d.name)


class WithShardPages(unittest.TestCase):
    def test_the_shards_of_a_pages_file_merge_back_into_all_of_its_pages(self):
        with tempfile.TemporaryDirectory() as d:
            pages = {'sample': [{'address': f'https://p{i}.example/', 'url': f'https://p{i}.example/'} for i in range(1, 8)]}
            parts = shard_pages.shards(pages, 3)
            for i, part in enumerate(parts, 1):
                lay(d, f'shard-{i}', report(*(p['address'] for p in part['sample'])), run(len(part['sample'])), times('2026-12-15T20:00:00Z', '2026-12-15T20:10:00Z'))
            pages_file = os.path.join(d, 'pages.json')
            with open(pages_file, 'w') as f: json.dump(pages, f)
            rep, rn, tm = ms.merge(d, pages=pages_file, shards=3)[(BUILD, 'devtools-1')]
            self.assertEqual((rn['tests'], tm['shards'], len([a for s in rep['suites'] for a in ms.merge_reports.specs(s)])), (7, 3, 7))


class Command(unittest.TestCase):
    def test_a_refusal_exits_non_zero_and_writes_nothing(self):
        with tempfile.TemporaryDirectory() as d:
            two_shards(os.path.join(d, 'in'), rep=report('https://a.example/'))
            done = subprocess.run([sys.executable, os.path.join(HERE, 'merge_shards.py'), os.path.join(d, 'in'), os.path.join(d, 'out')], capture_output=True, text=True)
            self.assertNotEqual(done.returncode, 0)
            self.assertIn('is walked by', done.stderr)
            self.assertFalse(os.path.exists(os.path.join(d, 'out')))

    def test_it_writes_the_layout_the_figure_is_read_from(self):
        with tempfile.TemporaryDirectory() as d:
            two_shards(os.path.join(d, 'in'))
            done = subprocess.run([sys.executable, os.path.join(HERE, 'merge_shards.py'), os.path.join(d, 'in'), os.path.join(d, 'out')], capture_output=True, text=True)
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual(sorted(os.listdir(os.path.join(d, 'out', 'held-out', BUILD, 'devtools-1'))), ['report.json', 'run.json', 'times.json'])


if __name__ == '__main__': unittest.main()
