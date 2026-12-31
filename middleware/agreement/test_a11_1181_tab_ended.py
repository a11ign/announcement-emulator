"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_a11_1181_tab_ended.py'   (from the repository root)

A11-1181: a page whose tab the kernel ends is over at once. One copy of the corpus walk under a limit (copy_limit.sh), in a real Chromium and with no Foresay, reads four generated pages that each take their memory
at another step of the reading, and a still page after each. Every one of the four is reported as not read, over the limit, and every still page is read. Before, a tab ended while the walk waited for the page to
settle was waited on until the test's own time ran out.

Needs what test_a11_1057_two_copies.py needs; skipped without, and failed there where PASS_SCOPE_REQUIRED=1 is set."""
import os, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import quiet_monitoring  # noqa: E402,F401
from test_a11_1057_two_copies import LIMIT_MIB, read_copy, start_copy, walked, why_not  # noqa: E402
from test_pass_scope import WHY_NOT                                                      # noqa: E402

# each page, and the phase of its reading in which its memory is taken
TAKES = {'loads.html': 'load', 'rests.html': 'load', 'settles.html': 'before the Tab walk', 'tabs.html': 'Tab walk'}
# far under the test's own 270 s, and far over the few seconds a page takes: this says that no time limit ended it
AT_ONCE_MS = 60_000


def durations(suite):
    """Each test's duration in ms, in the order `walked` lists them."""
    return [ms for child in suite.get('suites', []) for ms in durations(child)] + [spec['tests'][0]['results'][-1]['duration'] for spec in suite.get('specs', [])]


class TabsFirst(unittest.TestCase):
    """What the kernel is offered first. Needs a user service manager and no browser."""
    def setUp(self):
        if WHY_NOT:
            if os.environ.get('PASS_SCOPE_REQUIRED') == '1': self.fail(WHY_NOT)
            self.skipTest(WHY_NOT)

    def adj_in_a_copy_started_at(self, adj):
        """The oom_score_adj of a command in a copy whose caller has `adj`."""
        start = f'echo {adj} > /proc/self/oom_score_adj && exec sh "{os.path.join(HERE, "copy_limit.sh")}" 1 cat /proc/self/oom_score_adj'
        with tempfile.TemporaryDirectory() as folder:
            done = subprocess.run(['sh', '-c', start], cwd=folder, env={**os.environ, 'COPY_LIMIT_MIB': '200'}, capture_output=True, text=True, timeout=120, check=False)
        self.assertEqual(done.returncode, 0, done.stderr)
        return int(done.stdout.split()[-1])

    def test_a_copy_started_above_a_tab_is_put_below_it(self):
        self.assertEqual(self.adj_in_a_copy_started_at(500), 200)

    def test_a_copy_started_lower_is_not_raised(self):
        with open('/proc/self/oom_score_adj', encoding='utf-8') as f: own = min(int(f.read()), 200)
        self.assertEqual(self.adj_in_a_copy_started_at(own), own)


class TabEndedByTheKernel(unittest.TestCase):
    def setUp(self):
        if why := why_not():
            if os.environ.get('PASS_SCOPE_REQUIRED') == '1': self.fail(why)
            self.skipTest(why)
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup)
        self.home = folder.name

    def test_in_whatever_step_of_the_reading_the_test_ends_at_once_and_the_next_page_is_read(self):
        # one copy for each page: copy_limit.py refuses a run with several pages over the limit
        for page, phase in TAKES.items():
            with self.subTest(page):
                report, logged, output = read_copy(*start_copy(self, self.home, page, [page, 'still.html'], folder='a11-1181'))
                [taken, still] = walked(report)
                self.assertEqual((taken[:2], still), ((page, 'failed'), ('still.html', 'passed', None)), output)
                self.assertEqual((taken[2] and taken[2]['mb'], taken[2] and taken[2]['phase']), (LIMIT_MIB, phase), output)
                self.assertIn(f'{page}: not read, over its memory limit of {LIMIT_MIB} MB', output)
                self.assertEqual(logged['kills'], 1, output)      # the page was not opened again
                self.assertLess(durations({'suites': report['suites']})[0], AT_ONCE_MS, output)


if __name__ == '__main__': unittest.main()
