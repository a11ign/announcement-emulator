"""A11-1204: `check_kept_trees.py` on made recordings, with the replay stood in: it says what it compared, and fails where something differs or nothing was compared."""
import collections, contextlib, gzip, io, json, os, pathlib, sys, tempfile, unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import check_kept_trees as check

Recording = check.compare.Recording
Cut = collections.namedtuple('Cut', 'ports lines')


def snap(*names, page=1): return {'k': 'snap', 'body': {'page': page, 'url': 'http://127.0.0.1:18000/', 'nodes': [{'ix': ix, 'name': name} for ix, name in enumerate(names)]}}


class Transport(unittest.TestCase):
    def test_each_read_of_each_page_is_made_again_and_compared(self):
        found = check.transport([{'k': 'meta'}, snap('a', 'b'), snap('x', page=2), snap('a', 'c', 'd'), snap('a'), snap('a')])
        self.assertEqual((found['reads'], found['differ'], found['nodes']), (5, 0, 3))

    def test_a_tree_made_again_unlike_the_one_read_is_counted(self):
        with mock.patch.object(check.page_reader.PageProcess, '_tree_of', lambda self, count, changed: []):
            self.assertEqual(check.transport([snap('a'), snap('b')])['differ'], 2)


class Run(unittest.TestCase):
    def run_over(self, kept, rows=(snap('secret words'),), ports=(18000,), tested=(18000,)):
        """(exit status, what was printed) of a run over one made recording, whose replay writes `kept` as the check's lines."""
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'recording.jsonl.gz')
            with gzip.open(path, 'wt', encoding='utf-8') as f: f.write(''.join(json.dumps(row) + '\n' for row in rows))
            recording = Recording('160.0', folder, 'pages-000', 0, path, tested)

            def replay(cut, bundle, out):
                pathlib.Path(out).write_text(''.join(json.dumps(line) + '\n' for line in kept), encoding='utf-8')
                return 1.0

            printed = io.StringIO()
            with mock.patch.object(check.compare, 'recordings_named_by', lambda spec: [recording]), mock.patch.object(check, 'replay', replay), \
                 mock.patch.object(check.page_rows, 'cuts', lambda lines: [Cut(ports, list(lines))]), contextlib.redirect_stdout(printed), contextlib.redirect_stderr(printed):
                status = check.main([folder + ':18000', '--bundle', folder])
            return status, printed.getvalue()

    def test_nothing_that_differs_passes_and_no_word_of_the_page_is_printed(self):
        status, printed = self.run_over([{'nodes': 1, 'checked': ['held'], 'differ': []}])
        self.assertEqual(status, 0)
        self.assertIn('160.0 port 18000: kept facts: 1 trees compared, 0 differ; transport: 1 reads compared, 0 differ', printed)
        self.assertNotIn('secret', printed)

    def test_a_fact_that_differs_fails_and_is_named(self):
        status, printed = self.run_over([{'nodes': 1, 'checked': ['held'], 'differ': ['held']}])
        self.assertEqual(status, 1)
        self.assertIn('1 trees compared, 1 differ (held)', printed)

    def test_no_tree_compared_fails(self):
        self.assertEqual(self.run_over([])[0], 1)

    def test_a_tree_checked_with_no_fact_is_not_one_compared(self):
        self.assertEqual(self.run_over([{'nodes': 1, 'checked': [], 'differ': []}])[0], 1)

    def test_no_read_to_send_fails(self):
        self.assertEqual(self.run_over([{'nodes': 1, 'checked': ['held'], 'differ': []}], rows=({'k': 'meta'},))[0], 1)

    def test_a_tree_made_again_unlike_the_one_read_fails(self):
        with mock.patch.object(check.page_reader.PageProcess, '_tree_of', lambda self, count, changed: []):
            status, printed = self.run_over([{'nodes': 1, 'checked': ['held'], 'differ': []}])
        self.assertEqual(status, 1)
        self.assertIn('1 reads compared, 1 differ', printed)

    def test_a_port_that_no_recording_was_tested_on_fails(self):
        self.assertEqual(self.run_over([], ports=(18000,), tested=(1,))[0], 1)

    def test_a_page_that_no_cut_holds_fails(self):
        self.assertEqual(self.run_over([], ports=(1,))[0], 1)

    def test_a_pass_with_no_port_named_is_refused(self):
        with contextlib.redirect_stderr(io.StringIO()) as said: self.assertEqual(check.main(['somewhere']), 1)
        self.assertIn('name the pages', said.getvalue())


if __name__ == '__main__': unittest.main()
