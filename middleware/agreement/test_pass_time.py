"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_pass_time.py'   (from the repository root)

A11-947: a pass says at its start how long it should take and when it should end, from the last pass's time a page and the cores it has."""
import contextlib, io, json, os, tempfile, unittest
from unittest import mock

import pass_time as pt


class Expected(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup)
        self.times = os.path.join(folder.name, 'a', 'times.json')

    def test_it_is_the_last_passs_time_a_page_and_a_core_over_the_cores_this_one_has(self):
        pt.record('replay', 'full', pages=200, cores=8, seconds=2880, path=self.times)
        self.assertEqual(pt.expected('replay', 'full', 200, 8, self.times), (2880, 'full'))
        self.assertEqual(pt.expected('replay', 'full', 200, 4, self.times), (5760, 'full'))
        self.assertEqual(pt.expected('replay', 'full', 100, 8, self.times), (1440, 'full'))

    def test_no_pass_uses_more_cores_than_it_has_pages(self):
        pt.record('reading', 'only', pages=2, cores=8, seconds=100, path=self.times)
        self.assertEqual(pt.expected('reading', 'only', 2, 8, self.times), (100, 'only'))
        self.assertEqual(pt.expected('reading', 'only', 8, 8, self.times), (100, 'only'))

    def test_the_other_scope_of_the_same_mode_stands_in_and_the_other_mode_never_does(self):
        pt.record('reading', 'full', pages=10, cores=1, seconds=100, path=self.times)
        self.assertEqual(pt.expected('reading', 'only', 1, 1, self.times), (10, 'full'))
        self.assertIsNone(pt.expected('replay', 'full', 10, 1, self.times))

    def test_the_line_says_how_long_and_when_it_should_end(self):
        pt.record('replay', 'full', pages=200, cores=8, seconds=2880, path=self.times)
        self.assertEqual(pt.line('replay', 'full', 200, 8, 13 * 3600, self.times),
                         'expected to take about 48 min and to end at about 13:48 UTC (200 pages on 8 cores, from the time a page of the last full replay). Do not wrap it in a `timeout`')

    def test_a_reading_is_timed_by_its_copies_and_a_replay_by_its_cores_under_the_one_key(self):
        """A11-1090. Every checkout on the host reads the file, so the key stays `cores`."""
        self.assertEqual(self.run_main('record', 'reading', 'full', '--pages', '10', '--copies', '5', '--seconds', '100')[0], 0)
        with open(self.times) as f: self.assertEqual(json.load(f)['reading-full'], {'pages': 10, 'cores': 5, 'seconds': 100})
        self.assertIn('(10 pages on 10 copies, ', self.run_main('say', 'reading', 'full', '--pages', '10', '--copies', '12')[1])
        self.assertEqual(pt.expected('reading', 'full', 10, 10, self.times), (50, 'full'))
        for mode, wrong in (('reading', '--cores'), ('replay', '--copies')):
            with self.subTest(mode), self.assertRaises(SystemExit): self.run_main('say', mode, 'full', '--pages', '2', wrong, '2')

    def test_with_no_pass_timed_it_says_that_it_is_not_known(self):
        self.assertIn('how long this reading takes is not known', pt.line('reading', 'only', 2, 8, 0, self.times))

    def damaged(self):
        """Every way the file can be there and not be the pass times: cut off, another shape, an entry that cannot be worked with, not a file."""
        os.makedirs(os.path.dirname(self.times), exist_ok=True)
        for text in ('{"reading-full": ', '[]', '{"reading-full": {"pages": 0, "cores": 1, "seconds": 9}}', '{"reading-full": {"pages": 2}}', '{"reading-full": 9}'):
            with open(self.times, 'w') as f: f.write(text)
            yield text

    def run_main(self, *argv):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(pt, 'TIMES', self.times), contextlib.redirect_stdout(out), contextlib.redirect_stderr(err): status = pt.main(argv)
        return status, out.getvalue(), err.getvalue()

    def test_a_damaged_file_is_said_and_is_not_taken_for_no_pass_timed(self):
        for text in self.damaged():
            with self.subTest(text):
                status, out, _ = self.run_main('say', 'reading', 'full', '--pages', '2', '--copies', '2')
                self.assertEqual(status, 1)
                self.assertIn(f'how long this reading takes is not known: {self.times} cannot be read', out)
                self.assertIn('repair or remove it', out)
                self.assertNotIn('none has been timed', out)

    def test_a_damaged_file_is_left_as_it_is_and_the_time_that_was_not_kept_is_said(self):
        for text in self.damaged():
            with self.subTest(text):
                status, _, err = self.run_main('record', 'reading', 'only', '--pages', '2', '--copies', '2', '--seconds', '9')
                self.assertEqual(status, 1)
                self.assertIn(f"this pass's time is not kept: {self.times} cannot be read", err)
                with open(self.times) as f: self.assertEqual(f.read(), text)
                self.assertEqual(os.listdir(os.path.dirname(self.times)), [os.path.basename(self.times)])

    def test_a_file_that_cannot_be_opened_is_said_too(self):
        os.makedirs(self.times)      # a folder where the file goes
        self.assertIn('cannot be read', self.run_main('say', 'replay', 'only', '--pages', '2', '--cores', '2')[1])

    def test_a_pass_that_read_nothing_is_not_kept(self):
        pt.record('reading', 'only', pages=2, cores=0, seconds=100, path=self.times)
        self.assertFalse(os.path.exists(self.times))


if __name__ == '__main__': unittest.main()
