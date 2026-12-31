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

# A test for each page of $CORPUS_PAGES, each in a browser of its own. CRASHER's browser ends by a signal the first $CRASHES times it is read in a build; with $WALK_FAILS the walk of SOUND fails, its browser staying.
# The note is what the browser's own end says, as sample-suite/tests/corpus/browser-end.ts writes it.
NPX = '''import json, os, subprocess, sys
sys.path.insert(0, {here!r})
from test_own_page import GOOD, attachment, spec
listed = json.load(open(os.environ['CORPUS_PAGES']))
listed = listed if isinstance(listed, list) else listed['sample']
build = os.path.basename(os.environ['ANNOUNCEMENT_EMULATOR_PATH'])
with open({log!r}, 'a') as f: f.write(json.dumps([build, [p['address'] for p in listed]]) + '\\n')
specs = []
if os.environ.get('DIES') and sum(b == build for b, _ in map(json.loads, open({log!r}))) == 1: sys.exit(1)      # the first run leaves no report
for address in (p['address'] for p in listed):
    before = sum(address in pages and b == build for b, pages in map(json.loads, open({log!r})))
    crashes = address.endswith(':18527/') and before <= int(os.environ.get('CRASHES', '0'))
    fails = address.endswith(':18515/') and os.environ.get('WALK_FAILS')
    ended = subprocess.run([sys.executable, {browser!r}, *([] if crashes else ['--stays'])], capture_output=True).returncode
    ends = [{{'ended': 'browser', 'atMs': 5, 'phase': 'load'}}] if ended < 0 else []
    made = spec(address, GOOD, test_browser_end=ends)
    if ends or fails: made['tests'][0]['results'][0] = {{'status': 'failed', 'attachments': [attachment('test-browser-end.json', ends)]}}
    specs.append(made)
os.makedirs('test-results/announcement-emulator', exist_ok=True)
json.dump({{'config': {{'version': '1'}}, 'suites': [{{'specs': specs}}]}}, open('test-results/report.json', 'w'))
json.dump({{'workers': [{{'startup': {{'chromium': build}}}}]}}, open('test-results/announcement-emulator/run.json', 'w'))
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
                body = (f'case "$1 $2" in */own_page.py\\ *|*/page_queue.py\\ *|*/dev_loop.py\\ merge|*/dev_loop.py\\ whole) exec "{sys.executable}" "$@" ;; */dev_loop.py\\ pages) cp "{listed}" "$3"; exit 0 ;; '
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

    def test_a_failure_that_is_not_the_browsers_crash_is_not_read_again_beside_a_crash_that_is(self):
        with tempfile.TemporaryDirectory() as d:
            done, made = self.a_pass(d, CRASHES='1', WALK_FAILS='1')
            self.assertEqual(done.returncode, 0, done.stderr)      # the figure's own rule is the one that fails it (lost_pages.py), and it is stood in for here
            self.assertEqual([pages for _, pages in made], [[CRASHER, SOUND], [CRASHER]])
            results = {a: s['tests'][0]['results'][-1]['status'] for a, s in own_page.specs(self.kept(d, 'report.json'))}
            self.assertEqual(results, {CRASHER: 'passed', SOUND: 'failed'})
            self.assertIn('Readings repeated: 1 (18527)', text(d, 'out', 'dev-figure.txt'))

    def test_a_pass_of_a_few_pages_reads_it_again_and_fails_by_name_too(self):
        for crashes, status in (('1', 0), ('9', 1)):
            with self.subTest(crashes=crashes), tempfile.TemporaryDirectory() as d:
                done, _ = self.a_pass(d, args=('--only', '18527'), only=True, CRASHES=crashes)
                self.assertEqual(done.returncode, status, done.stderr)
                self.assertIn('18527: the browser', text(d, 'out' if not status else 'out.unfinished', 'only-pages.txt'))

    def test_a_run_that_died_in_the_queue_is_said_beside_the_figure(self):
        with tempfile.TemporaryDirectory() as d:
            done, made = self.a_pass(d, SHARDS='2', DIES='1')
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertIn('18527: its run died: it left no reading', text(d, 'out', 'dev-figure.txt'))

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
        rows = own_page.with_queued([], queue)
        self.assertEqual(own_page.said(rows), ['Readings repeated: 1 (18527)', 'Read again, and then read:', '  18527: its run died: its runtime failed'])

    def test_a_page_read_again_that_had_also_died_is_one_row_with_both_reasons(self):
        queue = {'pages': {'a': {'address': 'http://capture-host:18527/', 'deaths': 1, 'why': 'its runtime failed', 'state': 'kept'}}}
        rows = own_page.with_queued([{'address': CRASHER, 'reasons': ['its page crashed (load)'], 'valid': True}], queue)
        self.assertEqual(own_page.said(rows), ['Readings repeated: 1 (18527)', 'Read again, and then read:', '  18527: its run died: its runtime failed; its page crashed (load)'])

    def test_the_queue_keeps_why_a_run_died(self):
        queue = {'pages': {'p.json': {'address': CRASHER, 'deaths': 0, 'copy': 1}}, 'pending': [], 'say': os.devnull}
        with mock.patch('sys.stderr'): page_queue.died(queue, 'p.json', 'it left no reading', False)
        self.assertEqual(queue['pages']['p.json']['why'], 'it left no reading')


class Rows(unittest.TestCase):
    def test_a_page_whose_last_reading_crashed_is_not_read_though_it_left_a_whole_prediction(self):
        crash = report(spec(CRASHER, GOOD, test_browser_end=[{'ended': 'page', 'atMs': 5, 'phase': 'after the Tab walk'}]))
        (row,) = own_page.repeats(crash, crash, crashes_too=True)
        self.assertEqual((row['valid'], row['crashed']), (False, True))

    def test_a_repeat_that_left_no_report_still_counts_as_a_reading(self):
        crash = report(spec(CRASHER, GOOD, test_browser_end=[{'ended': 'page', 'atMs': 5, 'phase': 'load'}]))
        (row,) = own_page.repeats(crash, asked=[{CRASHER}, {CRASHER}], crashes_too=True)
        self.assertEqual(row['readings'], 3)

    def test_the_shared_repeat_leaves_a_crashed_page_to_its_own(self):
        left = {**GOOD, 'left': [{'kind': 'crashed', 'atMs': 5}]}
        made = report(spec(CRASHER, left, test_browser_end=[{'ended': 'page', 'atMs': 5, 'phase': 'Tab walk'}]), spec(SOUND, {**GOOD, 'left': [{'kind': 'closed', 'atMs': 5}]}))
        with tempfile.TemporaryDirectory() as d:
            own_page.write(os.path.join(d, 'report.json'), made)
            own_page.write(os.path.join(d, 'pages.json'), [{'address': CRASHER}, {'address': SOUND}])
            with mock.patch('sys.stdout'):
                own_page.main(['again', '--crashes', *(os.path.join(d, name) for name in ('report.json', 'pages.json', 'repeat.json'))])
            self.assertEqual(load(d, 'repeat.json'), [{'address': SOUND}])

    CRASH = [{'ended': 'page', 'atMs': 5, 'phase': 'load'}]

    def test_the_final_exam_says_no_crash_of_a_page_it_does_not_read_again_for_one(self):
        crash = report(spec(CRASHER, GOOD, test_browser_end=self.CRASH, test_opens={'opens': 2}))
        with tempfile.TemporaryDirectory() as d:
            own_page.write(os.path.join(d, 'report.json'), crash)
            own_page.write(os.path.join(d, 'run.json'), {'workers': []})
            own_page.replace_command(d, os.path.join(d, 'repeat'))
            self.assertEqual(load(d, 'repeated.json'), [])

    def test_a_live_page_that_crashed_gets_a_pages_file_of_its_own(self):
        live = 'https://www.example.gov/forms/a'
        with tempfile.TemporaryDirectory() as d:
            own_page.write(os.path.join(d, 'pages.json'), [{'address': live}])
            own_page.write(os.path.join(d, 'report.json'), report(spec(live, GOOD, test_browser_end=self.CRASH)))
            with mock.patch('sys.stdout'), mock.patch('sys.stderr'): own_page.crashed_command(os.path.join(d, 'pages.json'), 1, d, [os.path.join(d, 'report.json')])
            self.assertEqual(load(d, 'repeatc1-live0.json'), [{'address': live}])

    def test_a_browser_that_ended_before_the_runtime_reached_it_does_not_make_the_reading_another_builds(self):
        unnamed, named = {'startup': {'chromium': None}}, {'startup': {'chromium': test_dev_loop.A}}
        crash = report(spec(CRASHER, GOOD, test_browser_end=[{'ended': 'browser', 'atMs': 5, 'phase': 'load'}]))
        _, run = own_page.merge_runs([crash, report(spec(SOUND, GOOD))], [{'workers': [unnamed]}, {'workers': [named]}])
        self.assertEqual(run['workers'], [named])
        _, run = own_page.merge_runs([report(spec(SOUND, GOOD))], [{'workers': [unnamed]}])
        self.assertEqual(run['workers'], [unnamed])      # with no crash it is still a reading in no build, and not kept

    def test_a_page_opened_again_on_its_load_is_said(self):
        rows = own_page.reopened([report(spec(CRASHER, GOOD, test_opens={'opens': 3}), spec(SOUND, GOOD, test_opens={'opens': 1}))])
        self.assertEqual(own_page.said(rows), ['Readings repeated: 0', 'Opened again, the page having crashed on its load: 18527 (3 opens)'])


if __name__ == '__main__': unittest.main()
