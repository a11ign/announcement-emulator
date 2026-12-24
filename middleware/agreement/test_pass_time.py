"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_pass_time.py'   (from the repository root)

A11-947: a pass says at its start how long it should take and when it should end, from the last pass's time a page and the cores it has."""
import json, os, tempfile, unittest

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

    def test_with_no_pass_timed_it_says_that_it_is_not_known(self):
        self.assertIn('how long this reading takes is not known', pt.line('reading', 'only', 2, 8, 0, self.times))

    def test_a_pass_that_read_nothing_is_not_kept(self):
        pt.record('reading', 'only', pages=2, cores=0, seconds=100, path=self.times)
        self.assertFalse(os.path.exists(self.times))


if __name__ == '__main__': unittest.main()
