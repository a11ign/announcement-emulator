"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_a11_1181_tab_ended.py'   (from the repository root)

A11-1181: a page whose tab the kernel ends is over at once. One copy of the corpus walk under a limit (copy_limit.sh), in a real Chromium and with no Foresay, reads generated pages that each take their memory
at another step of the reading, and a still page after each. Every one of them is reported as not read, over the limit, and every still page is read. Before, a tab ended while the walk waited for the page to
settle was waited on until the test's own time ran out.

Needs what test_a11_1057_two_copies.py needs; skipped without, and failed there where PASS_SCOPE_REQUIRED=1 is set."""
import io, os, signal, subprocess, sys, tempfile, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import quiet_monitoring  # noqa: E402,F401
import copy_limit                                                                      # noqa: E402
from test_a11_1057_two_copies import LIMIT_MIB, read_copy, start_copy, walked, why_not  # noqa: E402
from test_pass_scope import WHY_NOT                                                      # noqa: E402

# each page, and the phase of its reading in which its memory is taken
# Where two share a phase, each page takes its memory only at what its own step does: the scroll pass, the move of its strip, the second load
TAKES = {'loads.html': 'load', 'rests.html': 'load', 'settles.html': 'before the Tab walk', 'scrolls.html': 'before the Tab walk', 'sideways.html': 'before the Tab walk',
         'reloads.html': 'before the Tab walk', 'tabs.html': 'Tab walk', 'types.html': 'after the Tab walk'}
# the walk loads a page again where the pages file says the box did
LISTING = {'reloads.html': {'walkStart': {'scrollY': 0, 'loadAgain': True}}}
SIDE_BY_SIDE = 2      # as test_a11_1057_two_copies.py runs them
# The kernel may end a second process with the tab before the tab's memory is back. Of the runner or a worker no test can report, and copy_limit.py reads the copy again without the page; where it was copy_limit.py
# itself, the copy ends with KILLED and no report. Only such a run is made again, this many times at most. A test that hangs, or that does not lay the kill to its page, does so every time.
TRIES = 3
READ_AGAIN = 'read again without it'
KILLED = 128 + signal.SIGKILL      # as copy_limit.sh hands it on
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


class WhatIsWritten(unittest.TestCase):
    """`put_tabs_first` over a file that stands for the kernel's: no scope and no browser, so it is never skipped."""
    def left_at(self, adj):
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'oom_score_adj')
            with open(path, 'w', encoding='utf-8') as f: f.write(f'{adj}\n')
            with mock.patch.object(copy_limit, 'ADJ_FILE', path): copy_limit.put_tabs_first()
            return int(copy_limit.read(path))

    def test_above_a_tab_is_lowered_below_it_and_lower_is_left(self):
        self.assertEqual([self.left_at(adj) for adj in (500, 201, 200, 0, -100)], [200, 200, 200, 0, -100])

    def test_a_file_that_cannot_be_read_is_said_and_the_copy_goes_on(self):
        with mock.patch.object(copy_limit, 'ADJ_FILE', '/no/such/file'), mock.patch('sys.stderr', new_callable=io.StringIO) as said:
            copy_limit.put_tabs_first()
        self.assertIn('the copy keeps its oom_score_adj', said.getvalue())


class ReadOnceMore(unittest.TestCase):
    """Which copies `read_one` starts again, over copies that ended as given: no scope and no browser, so it is never skipped."""
    READ = ({'suites': []}, {'kills': 1}, '')

    def read(self, *endings):
        """(what `read_one` gave, how often it started a copy again) where the copies ended with these statuses, one after the other; 0 is a copy that reports."""
        case, left = TabEndedByTheKernel(), list(endings)
        def start(*_): return 'a folder', mock.Mock(returncode=left.pop(0))
        def read_copy_that_ended(_, done):
            if done.returncode: raise AssertionError(f'exit code {done.returncode}')
            return self.READ
        with mock.patch.object(case, 'start', side_effect=start) as again, mock.patch(f'{__name__}.read_copy', read_copy_that_ended), mock.patch('sys.stderr', new_callable=io.StringIO):
            first = start()
            try: return case.read_one('a page', first), again.call_count
            except AssertionError as failed: return str(failed), again.call_count

    def test_a_copy_the_kernel_ended_whole_is_started_again(self):
        self.assertEqual(self.read(KILLED, 0), (self.READ, 1))

    def test_it_is_not_started_again_for_ever(self):
        self.assertEqual(self.read(*[KILLED] * TRIES), ('exit code 137', TRIES - 1))

    def test_a_copy_that_ended_otherwise_with_no_report_fails_at_once(self):
        self.assertEqual(self.read(1), ('exit code 1', 0))


class TabEndedByTheKernel(unittest.TestCase):
    def setUp(self):
        if why := why_not():
            if os.environ.get('PASS_SCOPE_REQUIRED') == '1': self.fail(why)
            self.skipTest(why)
        folder = tempfile.TemporaryDirectory(); self.addCleanup(folder.cleanup)
        self.home = folder.name

    def read_one(self, page, copy):
        """(report, the log's line, output) of the copy that read `page`, started again where the kernel ended more than a test could answer for."""
        for attempt in range(1, TRIES + 1):
            try:
                report, logged, output = read_copy(*copy)
                if READ_AGAIN not in output or attempt == TRIES: return report, logged, output
            except AssertionError:
                if copy[1].returncode != KILLED or attempt == TRIES: raise
                logged = f'the copy itself, status {KILLED}'
            print(f'{page}: more than the tab was ended, read once more: {logged}', file=sys.stderr)
            copy = self.start(page, f'{page}-{attempt}')

    def start(self, page, name):
        return start_copy(self, self.home, name, [page, 'still.html'], folder='a11-1181', listing=LISTING)

    def test_in_whatever_step_of_the_reading_the_test_ends_at_once_and_the_next_page_is_read(self):
        # one copy for each page: copy_limit.py refuses a run with several pages over the limit
        takes = list(TAKES.items())
        for first in range(0, len(takes), SIDE_BY_SIDE):
            copies = [(page, phase, self.start(page, page)) for page, phase in takes[first:first + SIDE_BY_SIDE]]
            for page, phase, copy in copies:
                with self.subTest(page):
                    report, logged, output = self.read_one(page, copy)
                    [taken, still] = walked(report)
                    self.assertEqual((taken[:2], still), ((page, 'failed'), ('still.html', 'passed', None)), output)
                    self.assertEqual((taken[2] and taken[2]['mb'], taken[2] and taken[2]['phase']), (LIMIT_MIB, phase), output)
                    self.assertIn(f'{page}: not read, over its memory limit of {LIMIT_MIB} MB', output)
                    self.assertEqual(logged['kills'], 1, output)      # the page was not opened again
                    self.assertLess(durations({'suites': report['suites']})[0], AT_ONCE_MS, output)


if __name__ == '__main__': unittest.main()
