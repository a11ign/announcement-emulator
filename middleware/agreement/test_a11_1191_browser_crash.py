"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_a11_1191_browser_crash.py'   (from the repository root)

A11-1191: a page whose browser crashed is read again, one that crashes each time fails the pass by name, and any other failure is not read again. dev_loop.sh itself, with a stand-in `npx` for a run of the corpus
and a stand-in browser that ends itself by a signal."""
import glob, json, os, sys, tempfile, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import quiet_monitoring  # noqa: E402,F401
from without_host_records import setUpModule, tearDownModule      # noqa: E402,F401  (unittest calls them)
import own_page, page_queue
import test_dev_loop
from test_own_page import GOOD, attachment, report, spec

CRASHER, SOUND = 'http://127.0.0.9:18527/', 'http://127.0.0.9:18515/'

# What a browser does on 18527: a failed check of its own, which is a SIGTRAP. It says on stdout that it is up, and `--stays` is one that does not end.
BROWSER = '''import os, signal, sys
print('up', flush=True)
if '--stays' not in sys.argv: os.kill(os.getpid(), signal.SIGTRAP)
'''

# A test for each page of $CORPUS_PAGES, each in a browser of its own. CRASHER's browser ends by a signal the first $CRASHES times it is read in a build; with $WALK_FAILS its browser stays and the walk fails.
# The note is what the browser's own end says, as sample-suite/tests/corpus/browser-end.ts writes it.
NPX = '''import json, os, subprocess, sys
sys.path.insert(0, {here!r})
from test_own_page import GOOD, attachment, spec
listed = json.load(open(os.environ['CORPUS_PAGES']))
listed = listed if isinstance(listed, list) else listed['sample']
build = os.path.basename(os.environ['ANNOUNCEMENT_EMULATOR_PATH'])
with open({log!r}, 'a') as f: f.write(json.dumps([build, [p['address'] for p in listed]]) + '\\n')
specs, unnamed = [], False
for address in (p['address'] for p in listed):
    before = sum(address in pages and b == build for b, pages in map(json.loads, open({log!r})))
    crashes = address.endswith(':18527/') and before <= int(os.environ.get('CRASHES', '0'))
    stays = address.endswith(':18527/') and os.environ.get('WALK_FAILS')
    ended = subprocess.run([sys.executable, {browser!r}, *([] if crashes else ['--stays'])], capture_output=True).returncode
    ends = [{{'ended': 'browser', 'atMs': 5, 'phase': 'load'}}] if ended < 0 else []
    made = spec(address, GOOD, test_browser_end=ends)
    if ends or stays: made['tests'][0]['results'][0] = {{'status': 'failed', 'attachments': [attachment('test-browser-end.json', ends)]}}
    unnamed = unnamed or bool(ends and os.environ.get('UNNAMED'))
    specs.append(made)
os.makedirs('test-results/announcement-emulator', exist_ok=True)
json.dump({{'config': {{'version': '1'}}, 'suites': [{{'specs': specs}}]}}, open('test-results/report.json', 'w'))
json.dump({{'workers': [{{'startup': {{'chromium': None if unnamed else build}}}}]}}, open('test-results/announcement-emulator/run.json', 'w'))
json.dump({{}}, open('test-results/announcement-emulator/records-0.json', 'w'))
'''


def stand_in(d):
    browser, script, log = (os.path.join(d, name) for name in ('browser.py', 'npx.py', 'runs.log'))
    with open(browser, 'w') as f: f.write(BROWSER)
    with open(script, 'w') as f: f.write(NPX.format(here=HERE, log=log, browser=browser))
    return f'exec "{sys.executable}" "{script}"', log


def load(*path):
    with open(os.path.join(*path), encoding='utf-8') as f: return json.load(f)


def text(*path):
    with open(os.path.join(*path), encoding='utf-8') as f: return f.read()


class Pass(unittest.TestCase):
    A, B = test_dev_loop.A, test_dev_loop.B

    def a_pass(self, d, builds=None, args=(), only=False, figure_status=0, shards=False, **env):
        """A pass of CRASHER and SOUND: (what it did, the runs as [build, pages])."""
        npx, log = stand_in(d)
        real = test_dev_loop.write_fake
        pages = (CRASHER, SOUND)
        listed = os.path.join(d, 'listed.json')
        with open(listed, 'w') as f: json.dump([{'address': a} for a in pages], f)
        def fake(directory, name, body):
            if name == 'python3':
                body = (f'case "$1 $2" in */own_page.py\\ *|*/dev_loop.py\\ merge|*/dev_loop.py\\ whole) exec "{sys.executable}" "$@" ;; */dev_loop.py\\ pages) cp "{listed}" "$3"; exit 0 ;; '
                        f'*/dev_loop.py\\ figure) [ {figure_status} -eq 0 ] || {{ echo "FIGURE NOT VALID" > "$3/dev-figure.txt"; exit {figure_status}; }} ;; esac\n') + body
            real(directory, name, body)
        with mock.patch.object(test_dev_loop, 'write_fake', fake):
            host = test_dev_loop.DevPages.__new__(test_dev_loop.OneReadingHeldBack)
            if only: host.a_before(d)
            done = host.whole_pass(d, npx=npx, pages_to_a_batch=pages, batches=1, args=args, how=test_dev_loop.HOW if only else test_dev_loop.A_PASS, DEV_LOOP_BUILDS=builds or f'{self.A}=1', **env)
        with open(log) as f: return done, [json.loads(line) for line in f]

    def kept(self, d, name, build=None):
        (folder,) = glob.glob(os.path.join(d, 'home', 'readings', '*' if name == 'report.json' else 'pass-*', build or self.A))
        return load(folder, name)

    def test_a_page_whose_browser_crashed_once_is_read_again_alone_and_the_pass_finishes_with_it(self):
        with tempfile.TemporaryDirectory() as d:
            done, made = self.a_pass(d, CRASHES='1')
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual([pages for _, pages in made], [[CRASHER, SOUND], [CRASHER]])
            read = {a: own_page.prediction_in(s) for a, s in own_page.specs(self.kept(d, 'report.json'))}
            self.assertEqual(read, {CRASHER: GOOD, SOUND: GOOD})
            said = text(d, 'out', 'dev-figure.txt')
        self.assertIn("Readings repeated: 1 (18527)", said)
        self.assertIn("18527: the browser's process ended (load) (2 readings)", said)
        self.assertNotIn('Not read', said); self.assertNotIn('fails', said)

    def test_a_page_that_crashed_twice_is_read_a_third_time(self):
        with tempfile.TemporaryDirectory() as d:
            done, made = self.a_pass(d, CRASHES='2')
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual([pages for _, pages in made], [[CRASHER, SOUND], [CRASHER], [CRASHER]])
            self.assertIn('(3 readings)', text(d, 'out', 'dev-figure.txt'))

    def test_a_page_that_crashes_each_time_fails_the_pass_by_name_after_three_readings(self):
        with tempfile.TemporaryDirectory() as d:
            done, made = self.a_pass(d, CRASHES='9')
            self.assertEqual([pages for _, pages in made], [[CRASHER, SOUND], [CRASHER], [CRASHER]])
            self.assertEqual(done.returncode, 1, done.stderr)
            self.assertIn('the browser crashed in the last reading of 18527: the pass fails', done.stderr)
            self.assertFalse(os.path.exists(os.path.join(d, 'out', 'dev-figure.txt')))      # not finished: what it wrote stays aside
            said = text(d, 'out.unfinished', 'dev-figure.txt')
        self.assertIn('Not read, by name: 18527', said); self.assertIn('(3 readings)', said)

    def test_it_fails_the_pass_where_both_builds_lost_the_page(self):
        with tempfile.TemporaryDirectory() as d:
            done, made = self.a_pass(d, builds=f'{self.A}=1 {self.B}=2', CRASHES='9')
            self.assertEqual([build for build, pages in made if CRASHER in pages], [self.A] * 3 + [self.B] * 3)
            self.assertEqual(done.returncode, 1, done.stderr)

    def test_a_figure_that_is_not_valid_still_says_why_each_page_was_read_again(self):
        with tempfile.TemporaryDirectory() as d:
            done, _ = self.a_pass(d, figure_status=3, CRASHES='9')
            self.assertEqual(done.returncode, 3, done.stderr)
            self.assertIn("18527: the browser's process ended (load) (3 readings)", text(d, 'out.unfinished', 'dev-figure.txt'))

    def test_a_failure_that_is_not_the_browsers_crash_is_not_read_again(self):
        with tempfile.TemporaryDirectory() as d:
            done, made = self.a_pass(d, WALK_FAILS='1')
            self.assertEqual(done.returncode, 0, done.stderr)      # the figure's own rule is the one that fails it (lost_pages.py), and it is stood in for here
            self.assertEqual([pages for _, pages in made], [[CRASHER, SOUND]])
            self.assertEqual([r['status'] for _, s in own_page.specs(self.kept(d, 'report.json')) for t in s['tests'] for r in t['results']], ['failed', 'passed'])
            self.assertIn('Readings repeated: 0', text(d, 'out', 'dev-figure.txt'))

    def test_a_browser_that_ended_before_the_runtime_reached_it_does_not_make_the_reading_another_builds(self):
        with tempfile.TemporaryDirectory() as d:
            done, made = self.a_pass(d, CRASHES='1', UNNAMED='1')
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertNotIn('another Chromium build', done.stderr)

    def test_a_pass_of_a_few_pages_reads_it_again_and_fails_by_name_too(self):
        for crashes, status in (('1', 0), ('9', 1)):
            with self.subTest(crashes=crashes), tempfile.TemporaryDirectory() as d:
                done, _ = self.a_pass(d, args=('--only', '18527'), only=True, CRASHES=crashes)
                self.assertEqual(done.returncode, status, done.stderr)
                self.assertIn('18527: the browser', text(d, 'out' if not status else 'out.unfinished', 'only-pages.txt'))

    def test_a_replay_of_the_recorded_batches_takes_the_last_reading(self):
        with tempfile.TemporaryDirectory() as d:
            done, _ = self.a_pass(d, args=('--record',), CRASHES='2')
            self.assertEqual(done.returncode, 0, done.stderr)
            (kept,) = glob.glob(os.path.join(d, 'home', 'readings', 'pass-*', self.A))
            batches = [os.path.basename(os.path.normpath(b)) for b in sorted(glob.glob(os.path.join(kept, 'batches', '*', '')))]
        self.assertEqual(batches, ['pages-000', 'repeatc1-18527', 'repeatc2-18527'])


class Queue(unittest.TestCase):
    def test_a_run_that_died_and_was_made_again_is_said_with_why(self):
        queue = {'pages': {'a': {'address': CRASHER, 'deaths': 1, 'why': 'its runtime failed', 'state': 'kept'}, 'b': {'address': SOUND, 'deaths': 0, 'state': 'kept'}}}
        rows = own_page.queued(queue)
        self.assertEqual(own_page.said(rows), ['Readings repeated: 1 (18527)', 'Read again, and then read:', '  18527: its run died: its runtime failed'])

    def test_the_queue_keeps_why_a_run_died(self):
        queue = {'pages': {'p.json': {'address': CRASHER, 'deaths': 0, 'copy': 1}}, 'pending': [], 'say': os.devnull}
        with mock.patch('sys.stderr'): page_queue.died(queue, 'p.json', 'it left no reading', False)
        self.assertEqual(queue['pages']['p.json']['why'], 'it left no reading')


class Rows(unittest.TestCase):
    def test_a_page_opened_again_on_its_load_is_said(self):
        rows = own_page.reopened([report(spec(CRASHER, GOOD, test_opens={'opens': 3}), spec(SOUND, GOOD, test_opens={'opens': 1}))])
        self.assertEqual(own_page.said(rows), ['Readings repeated: 0', 'Opened again, the page having crashed on its load: 18527 (3 opens)'])


if __name__ == '__main__': unittest.main()
