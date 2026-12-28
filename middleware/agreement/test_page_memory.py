"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement   (from the repository root)

What each page of a reading held in memory (A11-940), read from the reports of hand-made readings."""
import quiet_monitoring  # noqa: F401
import base64, contextlib, io, json, os, tempfile, unittest

import page_memory


def memory(copy, renderer=100, growth=0, workers=1):
    sizes = lambda mb: {'renderer': mb, 'rendererRss': mb, 'browser': mb, 'copy': mb}
    peak = {key: {'mb': mb, 'atS': 1, 'phase': 'Tab walk'} for key, mb in (('renderer', renderer), ('rendererRss', renderer), ('browser', renderer * 2), ('copy', copy))}
    return {'workers': workers, 'samples': 3, 'peak': peak, 'tabWalk': {'start': sizes(renderer - growth), 'end': sizes(renderer)}}


def spec(address, report):
    attachments = [] if report is None else [{'name': 'test-memory.json', 'body': base64.b64encode(json.dumps(report).encode()).decode()}]
    return {'title': f'keyboard walk of {address}', 'tests': [{'results': [{'status': 'passed', 'attachments': attachments}]}]}


class PageMemory(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = folder.name

    def reading(self, name, build, pages):
        os.makedirs(os.path.join(self.folder, name, build))
        report = {'suites': [{'title': 'corpus.spec.ts', 'specs': [], 'suites': [{'specs': [spec(a, m) for a, m in pages]}]}]}
        with open(os.path.join(self.folder, name, build, 'report.json'), 'w') as f: json.dump(report, f)
        return os.path.join(self.folder, name)

    def run_command(self, *argv):
        out = io.StringIO()
        with contextlib.redirect_stdout(out): page_memory.main(list(argv))
        return out.getvalue()

    def test_the_table_is_ordered_by_the_whole_copy_and_holds_the_top_pages(self):
        readings = self.reading('one', '160', [('http://a/', memory(500)), ('http://b/', memory(900, renderer=600, growth=450)), ('http://c/', memory(100))])
        rows = [line for line in self.run_command('table', readings, '--top', '2').splitlines() if line.startswith('| http')]
        self.assertEqual(rows, ['| http://b/ | 160 | 600 | 1200 | 900 | 450 |', '| http://a/ | 160 | 100 | 200 | 500 | 0 |'])

    def test_each_build_has_its_row_and_two_readings_of_one_give_the_larger(self):
        first, second = self.reading('one', '160', [('http://a/', memory(500))]), self.reading('two', '160', [('http://a/', memory(800))])
        self.reading('two', '159', [('http://a/', memory(300))])
        rows = [line for line in self.run_command('table', first, second).splitlines() if line.startswith('| http')]
        self.assertEqual([row.split(' | ')[1] for row in rows], ['159', '160'])
        self.assertIn('| 800 |', rows[1])

    def test_a_page_with_no_figure_is_named_and_is_not_in_the_table(self):
        readings = self.reading('one', '160', [('http://a/', memory(500)), ('http://gone/', None), ('http://mac/', {'unavailable': 'no /proc'}), ('http://two/', memory(9000, workers=2)),
                                               ('http://unread/', {'workers': 1, 'samples': 0, 'peak': {}, 'lastFailure': 'EACCES'})])
        printed = self.run_command('table', readings)
        self.assertIn('4 readings of a page gave no whole-copy figure:', printed)
        self.assertIn('* http://gone/ (160): no memory report', printed)
        self.assertIn('* http://mac/ (160): unavailable: no /proc', printed)
        self.assertIn('* http://two/ (160): the whole copy is of 2 workers; its largest renderer held 100 MB', printed)
        self.assertIn('* http://unread/ (160): no sample was read (EACCES)', printed)
        self.assertEqual([line.split(' | ')[0] for line in printed.splitlines() if line.startswith('| http')], ['| http://a/'])

    def test_a_peak_that_may_be_short_is_said_to_be(self):
        closed = {**memory(1600), 'overLimit': {'mb': 1500}}
        readings = self.reading('one', '160', [('http://closed/', closed), ('http://gappy/', {**memory(500), 'failedSamples': 4}), ('http://whole/', memory(100))])
        printed = self.run_command('table', readings)
        self.assertIn('* http://closed/ (160): its tab was closed at the limit', printed)
        self.assertIn('* http://gappy/ (160): 4 samples failed', printed)
        self.assertNotIn('* http://whole/', printed)
        self.assertIn('readings that may hold more than was seen: 2.', self.run_command('suggest', readings))

    def test_the_memory_module_loads_beside_an_older_walk(self):
        '''production_exam.sh puts the walk of before #103 in this suite's place, which exports nothing memory.ts could ask it for.'''
        with open(os.path.join(os.path.dirname(__file__), '..', 'sample-suite', 'tests', 'corpus', 'memory.ts'), encoding='utf-8') as f: self.assertNotIn('./walk.ts', f.read())

    def test_the_servers_address_is_written_as_the_committed_files_write_it(self):
        self.assertEqual(page_memory.page_name('keyboard walk of http://10.1.2.3:18115/x'), 'http://capture-host:18115/x')

    def test_the_figure_is_the_largest_copy_with_a_quarter_more_rounded_up_to_the_next_quarter_gb(self):
        # 1000 MB x 1.25 = 1250 MB = 1.22 GB; 819.2 MB x 1.25 is 1 GB exactly, and one MB more is the next step
        for copy, figure in ((1000, '1.25 GB a copy (1280 MB)'), (819, '1 GB a copy (1024 MB)'), (820, '1.25 GB a copy')):
            readings = self.reading(f'copy-{copy}', '160', [('http://a/', memory(copy)), ('http://small/', memory(10))])
            self.assertIn(figure, self.run_command('suggest', readings))

    def test_no_figure_at_all_and_a_folder_that_is_no_reading_are_refused(self):
        for readings in (self.reading('none', '160', [('http://a/', None)]), self.folder + '/absent'):
            with self.assertRaises(SystemExit) as refused: page_memory.main(['suggest', readings])
            self.assertIn('page_memory.py:', str(refused.exception))


if __name__ == '__main__': unittest.main()
