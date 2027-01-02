"""A11-1293: exam 9. python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_sealed_exam.py'   (from the repository root)"""
import contextlib, glob, hashlib, io, json, os, re, tempfile, unittest
from unittest import mock

import quiet_monitoring  # noqa: F401
import production_exam as exam
import sealed_exam
import test_production_exam_5 as five

HERE = os.path.dirname(os.path.abspath(__file__))
RESULTS = os.path.join(HERE, '..', 'results', 'production-exam-9')
SIZES = {'a': 19, 'b': 28, 'c': 28, 'd': 24}


def write(path, value):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f: json.dump(value, f)


def read(path):
    with open(path, encoding='utf-8') as f: return json.load(f)


def sha256(path):
    with open(path, 'rb') as f: return hashlib.sha256(f.read()).hexdigest()


def tree(root): return {os.path.relpath(p, root): sha256(p) for p in glob.glob(os.path.join(root, '**'), recursive=True) if os.path.isfile(p)}


def quietly(call, *args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out): found = call(*args)
    return found, out.getvalue()


def sealed_folders(root, sizes=SIZES):
    """Made-up sealed folders and the split files that name their lists. Returns the live addresses."""
    live, n = [], 0
    for batch, size in sizes.items():
        folder, pages = os.path.join(root, 'sealed', batch), []
        for i in range(size):       # each batch numbers its saved copies from the start
            n += 1
            address = f'https://site{n}.example/'
            pages.append({'live': address, 'address': f'http://10.0.0.1:{20000 + n}/', 'url': f'http://10.0.0.1:{20000 + n}/', 'category': 'gov' if n % 2 else 'news', 'title': f'Title {n}'})
            write(os.path.join(folder, 'snapshots', f'page-{i}', 'index.json'), {'address': address})
            write(os.path.join(folder, 'hars', f'page-{i}.har'), {})
            live.append(address)
        write(os.path.join(folder, 'list.json'), {'sample': pages})
        write(os.path.join(root, 'splits', f'split-{batch}.json'), {'sealedListSha256': sha256(os.path.join(folder, 'list.json'))})
    return live


class Take(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = folder.name
        self.sealed, self.splits, self.home, self.results = (os.path.join(self.root, name) for name in ('sealed', 'splits', 'home', 'results'))

    def take(self): return quietly(sealed_exam.take, self.sealed, self.splits, self.home, self.results)[1]

    def refused(self):
        with self.assertRaises(SystemExit) as raised: self.take()
        self.assertFalse(os.path.exists(self.home))
        self.assertFalse(os.path.exists(self.results))
        self.assertNotIn('example', str(raised.exception))
        return str(raised.exception)

    def test_the_first_50_by_hash_are_copied_and_the_sealed_folders_stay_as_they_were(self):
        live = sealed_folders(self.root)
        before = tree(self.sealed)
        said = self.take()
        ordered = sorted(live, key=lambda a: hashlib.sha256(f'exam-9:{a}'.encode()).hexdigest())
        pages = read(os.path.join(self.home, 'selection-host.json'))['sample']
        self.assertEqual([p['address'] for p in pages], ordered[:50])
        self.assertEqual({(p['url'] == p['live'] == p['address'], p['role']) for p in pages}, {(True, 'exam')})
        self.assertEqual(sorted(read(os.path.join(d, 'index.json'))['address'] for d in glob.glob(os.path.join(self.home, 'snapshots', '*'))), sorted(ordered[:50]))
        self.assertEqual(len(os.listdir(os.path.join(self.home, 'hars'))), 50)
        self.assertEqual(os.stat(self.home).st_mode & 0o777, 0o700)
        self.assertEqual(tree(self.sealed), before)
        selection = read(os.path.join(self.results, 'selection.json'))
        self.assertEqual((selection['sealedPages'], selection['taken']['pages'], selection['kept']['pages']), (99, 50, 49))
        self.assertEqual(selection['kept']['sha256'], hashlib.sha256(''.join(f'{a}\n' for a in sorted(ordered[50:])).encode()).hexdigest())
        self.assertEqual(sum(selection['kept']['category'].values()), 49)
        for text in (json.dumps(selection), said.replace(self.home, '')): self.assertNotRegex(text, r'https?:|site\d|10\.0\.0\.1|Title')

    def test_a_changed_list_is_refused(self):
        sealed_folders(self.root)
        listed = os.path.join(self.sealed, 'c', 'list.json')
        write(listed, {'sample': read(listed)['sample'][1:]})
        self.assertIn('batch c', self.refused())

    def test_a_missing_batch_is_refused(self):
        sealed_folders(self.root, {k: v for k, v in SIZES.items() if k != 'd'})
        with self.assertRaises(OSError): self.take()
        self.assertFalse(os.path.exists(self.home))

    def test_a_total_other_than_99_is_refused(self):
        sealed_folders(self.root, {**SIZES, 'd': 23})
        self.assertIn('98 sealed pages', self.refused())

    def test_a_missing_saved_copy_is_refused_without_naming_the_page(self):
        live = sealed_folders(self.root)
        first = min(live, key=lambda a: hashlib.sha256(f'exam-9:{a}'.encode()).hexdigest())
        for path in glob.glob(os.path.join(self.sealed, '*', 'snapshots', '*', 'index.json')):
            if read(path)['address'] == first: write(path, {'address': 'https://another.invalid/'})
        self.assertIn('no saved copy', self.refused())

    def test_an_exam_home_that_is_there_is_not_written_over(self):
        sealed_folders(self.root)
        os.makedirs(self.home)
        with self.assertRaises(SystemExit): self.take()
        self.assertEqual(os.listdir(self.home), [])


class Jobs(unittest.TestCase):
    def test_the_first_ten_are_their_own_part(self):
        with tempfile.TemporaryDirectory() as root:
            write(os.path.join(root, 'pages.json'), {'rule': 'r', 'sample': list(range(50))})
            quietly(sealed_exam.parts, os.path.join(root, 'pages.json'), root)
            self.assertEqual([read(os.path.join(root, f'part-{i}.json'))['sample'] for i in (1, 2)], [list(range(10)), list(range(10, 50))])

    def test_a_failed_capture_and_an_unfinished_load_are_retried_and_a_page_that_differs_is_not(self):
        why = {'g1': exam.NOT_CAPTURED, 'g2': exam.LOAD_DID_NOT_END, 'g3': 'differ between boxes: x and y'}
        with tempfile.TemporaryDirectory() as root:
            gate, real, out = (os.path.join(root, name) for name in ('gate.json', 'real.json', 'out.json'))
            write(gate, {'sample': [{'address': f'g{n}', 'live': f'l{n}'} for n in range(5)]})
            write(real, {'rule': 'r', 'sample': [{'address': f'r{n}', 'live': f'l{n}'} for n in range(5)]})
            with mock.patch.object(exam, 'lost_pages', lambda records, addresses: why):
                again, said = quietly(sealed_exam.retry, gate, root, real, out)
            self.assertEqual((again, [p['address'] for p in read(out)['sample']]), (2, ['r1', 'r2']))
            self.assertIn('1 out with no retry', said)


def row(address, kind='fleet-vs-passive', ok=True): return {'address': address, 'kind': kind, 'ok': ok}


def missed(port, fleet, ours, channel='links'): return {'port': port, 'fleet_text_1': fleet, 'foresay_text': ours, 'channel': channel, 'same_control': True, 'fleet_says_off_screen': False, 'foresay_says_off_screen': False}


class Figures(unittest.TestCase):
    ROWS = [row('p1'), row('p1'), row('p2'), row('p2', ok=False), row('p2', ok=False), row('p3'), row('p3', 'fleet-differs', False), row('p4', 'unfinished-sweep', False), row('p1', 'second-run', False)]

    def figures(self): return sealed_exam.figure_of(self.ROWS, [missed(2, 'link, A', 'A'), missed(2, 'link, B', 'B')])

    def test_strict_agreement_the_median_page_and_the_pages_with_no_miss(self):
        found = self.figures()
        self.assertEqual((found['agreed'], found['units'], found['all']), (4, 6, 8))
        self.assertEqual((found['pages'], found['pagesCompared']), (4, 3))
        self.assertEqual((found['noMiss'], found['noMissAllCompared'], found['mostMissesOnOnePage']), (2, 1, 2))
        self.assertEqual(found['medianPage'], 1.0)
        self.assertEqual(found['leftOut'], {'fleet-differs': 1, 'unfinished-sweep': 1})

    def test_rules_come_commonest_first_with_their_pages(self):
        found = sealed_exam.rules_of([missed(1, 'clickable, A', 'A'), missed(1, 'link, A', 'A'), missed(1, 'link, B', 'B'), missed(2, 'link, C', 'C')])
        self.assertEqual(found, [{'rule': 'role', 'units': 3, 'pages': 2}, {'rule': 'clickable', 'units': 1, 'pages': 1}])

    def test_a_table_of_units_that_is_not_the_scores_is_refused(self):
        with self.assertRaises(SystemExit): sealed_exam.figure_of(self.ROWS, [])

    def test_the_tables_say_every_column_from_the_figures(self):
        of = {'off': self.figures(), 'on': self.figures()}
        text = sealed_exam.tables({'builds': {build: of for build in sealed_exam.BUILDS}})
        self.assertIn('| **strict agreement** |' + ' **50.0%** (4 of 8) |' * 4, text)
        self.assertIn('| role | 2 | 1 | 2 | 1 |', text)
        self.assertIn('`fleet-differs`) |' + ' 1 |' * 4, text)


class Report(unittest.TestCase):
    """The whole of `report` over a made-up home: two pages, one of which has no `asked` sweep."""
    def test_the_committed_files_hold_counts_and_the_setting_on_leaves_out_the_page_with_no_asked_sweep(self):
        pages = [f'http://capture-host:2030{n}/' for n in (0, 1)]
        environment = {'workerCode': 'w', 'screenReaderVersion': '2026.3.2', 'browserVersion': '156', 'screenReaderBackend': 'own', 'windowSize': '1920x1080'}
        with tempfile.TemporaryDirectory() as home:
            results = os.path.join(home, 'out')
            write(os.path.join(results, 'freeze-readings.json'), {'foresayCommit': 'abc', 'scorerCommit': 'abc'})
            write(os.path.join(home, 'records', 'r.json'), {'status': 200, 'capture': {'environment': environment, 'diagnostics': []}})
            write(os.path.join(home, 'exam-host', 'substitutions.json'), [{'why': 'differ between boxes: the address or the title'}])
            write(os.path.join(home, 'score-scrolled', 'frozen', 'readings', 'left-out.json'), {build: [pages[1]] for build in sealed_exam.BUILDS})
            for setting, folder, units in (('off', 'score', 'units'), ('on', 'score-scrolled', os.path.join('scrolled-home', 'units'))):
                rows = [row(pages[0]), row(pages[1], ok=False)]
                lines = [{**missed(20301, 'link, A', 'A'), 'build': build, 'in_figure': True, 'verdict': 'miss'} for build in sealed_exam.BUILDS]
                os.makedirs(os.path.join(home, units))
                with open(os.path.join(home, units, 'units.jsonl'), 'w', encoding='utf-8') as f: f.writelines(json.dumps(line) + '\n' for line in lines)
                for build in sealed_exam.BUILDS:
                    there = os.path.join(home, folder, 'frozen', 'work', 'held-out', build, sealed_exam.READING)
                    write(os.path.join(there, 'agreement.json'), {'rows': rows})
                    write(os.path.join(there, 'rates.json'), {'headline': {'agreed': 1, 'units': 2}, 'pages': 2, 'shapes': {'https://site.example/': 1}})
            quietly(sealed_exam.report, home, results, '0.1.0', ['fj-1'])
            figures = read(os.path.join(results, 'figures.json'))
            build = figures['builds'][sealed_exam.BUILDS[0]]
            self.assertEqual([(build[s]['agreed'], build[s]['units']) for s in ('off', 'on')], [(1, 2), (1, 1)])
            self.assertEqual(figures['leftOutOfOn'], dict.fromkeys(sealed_exam.BUILDS, 1))
            self.assertEqual((figures['worker'], figures['nvda'], figures['lost']), ('0.1.0', '2026.3.2', {'differ between boxes: the address or the title': 1}))
            self.assertEqual(read(os.path.join(results, 'coverage.json'))['groups'], [])
            self.assertEqual(sorted(read(os.path.join(results, 'held-out', sealed_exam.BUILDS[0], sealed_exam.READING, 'rates.json'))), ['headline', 'pages'])

    def test_captures_that_differ_in_a_version_are_refused(self):
        with tempfile.TemporaryDirectory() as root:
            for n in (1, 2): write(os.path.join(root, f'{n}.json'), {'status': 200, 'capture': {'environment': {'workerCode': f'w{n}'}}})
            with self.assertRaises(SystemExit) as raised: sealed_exam.environment(root)
            self.assertIn('workerCode', str(raised.exception))


class Starts(unittest.TestCase):
    def of(self, *marks): return sealed_exam.start_of({'capture': {'diagnostics': list(marks)}})

    def test_a_start_made_ready_ahead_and_a_launched_one_are_new(self):
        self.assertEqual(self.of({'event': 'preparedStartTaken'}, {'event': 'nvdaStart', 'prepared': True}), 'new')
        self.assertEqual(self.of({'event': 'nvdaStart', 'reused': False}, {'event': 'browserLaunched'}), 'new')

    def test_a_reused_or_adopted_nvda_is_not_new(self):
        for nvda in ({'reused': True}, {'adopted': True}): self.assertEqual(self.of({'event': 'preparedStartTaken'}, {'event': 'nvdaStart', **nvda}), 'not new')

    def test_a_start_that_does_not_say_both_are_new_is_not_recorded(self):
        self.assertEqual(self.of({'event': 'nvdaStart', 'prepared': True}), 'not recorded')
        self.assertEqual(self.of({'event': 'nvdaStart'}, {'event': 'browserLaunched'}), 'not recorded')


class TheExam(unittest.TestCase):
    def test_exam_9_takes_50_and_commits_no_title(self):
        code = 'import production_exam as pe; print(pe.EXAM_PAGES, pe.ROUND_NAME in pe.UNQUOTED)'
        self.assertEqual(five.in_exam('production-exam-9', code), '50 True')


class Committed(unittest.TestCase):
    def test_nothing_in_the_exams_folder_names_a_page(self):
        files = [p for p in glob.glob(os.path.join(RESULTS, '**'), recursive=True) if os.path.isfile(p)]
        self.assertTrue(files)
        for path in files:
            with open(path, encoding='utf-8') as f: text = f.read()
            text = re.sub(r'https://linear\.app/a11ign/\S+', '', text)
            self.assertNotRegex(text, r'https?:|capture-host|:203[0-4]\d\b|"title"', os.path.basename(path))

    def test_the_readmes_tables_are_the_committed_figures(self):
        figures = os.path.join(RESULTS, 'figures.json')
        if not os.path.exists(figures): self.skipTest('not read yet')
        with open(os.path.join(RESULTS, 'README.md'), encoding='utf-8') as f: self.assertIn(sealed_exam.tables(read(figures)), f.read())


if __name__ == '__main__': unittest.main()
