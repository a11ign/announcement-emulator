"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_a11_1194_one_queue.py'   (from the repository root)

A11-1194: the pages of both builds wait in one queue, and each build keeps its own project, folder, report and failures. dev_loop.sh itself, with a stand-in `npx` for a run of the corpus."""
import glob, json, os, sys, tempfile, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import quiet_monitoring  # noqa: E402,F401
from without_host_records import setUpModule, tearDownModule      # noqa: E402,F401  (unittest calls them)
import own_page
import test_dev_loop
from test_own_page import GOOD

A, B = test_dev_loop.A, test_dev_loop.B
SLOW, OTHER = 'http://127.0.0.9:18540/', 'http://127.0.0.9:18515/'
# how long the slow page waits for a page of the second build to start before the run is given up as failed: the last guard, reached only where the builds are read in turn
LIMIT = 20

# A run for one page. It notes the build, the pages, its project, its browser's cache and, as it starts and ends, itself. With $HOLD the slow page of the first build ends only once both pages of the second have, each of which takes $HOLD seconds.
# $DIES=<port> ends every run of that page of the second build with nothing left; $FAILS=<port> ends it with a failed runtime; $CRASHES=<port> has its browser crash in every reading of it in the second build.
# It notes too which build measured the walk starts its pages file says (MEASURE, the stand-in for earlier_probes.mjs).
NPX = '''import json, os, sys, time
sys.path.insert(0, {here!r})
from test_own_page import GOOD, attachment, spec
listed = json.load(open(os.environ['CORPUS_PAGES']))
listed = listed if isinstance(listed, list) else listed['sample']
pages = [p['address'] for p in listed]
cache = os.environ['ANNOUNCEMENT_EMULATOR_PATH']
build = os.path.basename(cache)
def note(event):
    walks = [p.get('walkStart', {{}}).get('measuredIn') for p in listed]
    with open({log!r}, 'a') as f: f.write(json.dumps({{'event': event, 'build': build, 'pages': pages, 'cwd': os.getcwd(), 'cache': cache, 'walks': walks}}) + '\\n')
note('start')
def ended(): return sum(row['build'] == {second!r} and row['event'] == 'end' for row in map(json.loads, open({log!r})))
if os.environ.get('HOLD') and build == {second!r}: time.sleep(float(os.environ['HOLD']))
if os.environ.get('HOLD') and build == {first!r} and {slow!r} in pages:
    until = time.time() + {limit}
    while ended() < 2:
        if time.time() > until: note('gave up'); break
        time.sleep(0.05)
    time.sleep(2 * float(os.environ['HOLD']))      # the other copy has nothing left to take meanwhile: idle time, long enough to be told
if build == {second!r} and any(a.endswith(':%s/' % os.environ.get('DIES')) for a in pages): sys.exit(1)
failed = build == {second!r} and any(a.endswith(':%s/' % os.environ.get('FAILS')) for a in pages)
os.makedirs('test-results/announcement-emulator', exist_ok=True)
def read(address):
    if build != {second!r} or not address.endswith(':%s/' % os.environ.get('CRASHES')): return spec(address, GOOD)
    ends = [{{'ended': 'page', 'atMs': 5, 'phase': 'load'}}]
    made = spec(address, GOOD, test_browser_end=ends)
    made['tests'][0]['results'][0] = {{'status': 'failed', 'attachments': [attachment('test-browser-end.json', ends)]}}
    return made
json.dump({{'config': {{'version': '1'}}, 'suites': [{{'specs': [read(a) for a in pages]}}]}}, open('test-results/report.json', 'w'))
json.dump({{'workers': [{{'startup': {{'chromium': build}}, **({{'failure': 'the runtime exited SIGKILL'}} if failed else {{}})}}]}}, open('test-results/announcement-emulator/run.json', 'w'))
json.dump({{}}, open('test-results/announcement-emulator/records-0.json', 'w'))
note('end')
'''

# writes into each page of the pages file `$1` the build whose project it runs in; fails in the project of $NO_WALKS_OF
MEASURE = '''import json, os, sys
if os.path.basename(os.getcwd()) == os.environ.get('NO_WALKS_OF'): sys.exit(1)
with open(sys.argv[1]) as f: pages = json.load(f)
for page in pages: page['walkStart'] = {'earlierTabs': [1], 'measuredIn': os.path.basename(os.getcwd())}
with open(sys.argv[1], 'w') as f: json.dump(pages, f)
'''


class OneQueue(unittest.TestCase):
    PAGES = (SLOW, OTHER)

    def a_pass(self, d, **env):
        """A pass of the two pages in both builds by two copies: (what it did, what the runs noted)."""
        script, log, listed = (os.path.join(d, name) for name in ('npx.py', 'runs.log', 'listed.json'))
        with open(script, 'w') as f: f.write(NPX.format(here=HERE, log=log, first=A, second=B, slow=SLOW, limit=LIMIT))
        with open(listed, 'w') as f: json.dump([{'address': a, 'walkStart': {'earlierTabs': [1]}} for a in self.PAGES], f)
        measure = os.path.join(d, 'measure.py')
        with open(measure, 'w') as f: f.write(MEASURE)
        real = test_dev_loop.write_fake
        def fake(directory, name, body):
            if name == 'node': body = f'case "$1" in */earlier_probes.mjs) exec "{sys.executable}" "{measure}" "$2" ;; esac\n' + body
            if name == 'python3':
                body = (f'case "$1 $2" in */dev_loop.py\\ batches) case "$5" in */batches/"${{NO_PAGES_OF:-none}}") exit 1 ;; esac ;; esac\n'
                        f'case "$1 $2" in */replay_pass.py\\ meta) [ "$3" != "${{NO_HEADER_OF:-none}}" ] || exit 1 ;; esac\n'
                        f'case "$1 $2" in */own_page.py\\ *|*/dev_loop.py\\ batches|*/dev_loop.py\\ merge|*/dev_loop.py\\ whole) exec "{sys.executable}" "$@" ;; */dev_loop.py\\ pages) cp "{listed}" "$3"; exit 0 ;; esac\n') + body
            real(directory, name, body)
        with mock.patch.object(test_dev_loop, 'write_fake', fake):
            host = test_dev_loop.OneReadingHeldBack('setUp')
            done = host.whole_pass(d, npx=f'exec "{sys.executable}" "{script}"', SHARDS='2', DEV_LOOP_BUILDS=f'{A}=1 {B}=2', **env)
        with open(log) as f: return done, [json.loads(line) for line in f]

    def kept(self, d, build, name):
        (path,) = glob.glob(os.path.join(d, 'home', 'readings', '**', build, name), recursive=True)
        with open(path) as f: return json.load(f)

    def read_in(self, d, build): return sorted(a for a, _ in own_page.specs(self.kept(d, build, 'report.json')))

    def test_a_page_of_the_second_build_starts_while_the_slow_page_of_the_first_is_read_and_each_is_read_once_by_its_own(self):
        with tempfile.TemporaryDirectory() as d:
            done, noted = self.a_pass(d, HOLD='2')
            self.assertEqual(done.returncode, 0, done.stderr)
            self.assertEqual([row for row in noted if row['event'] == 'gave up'], [], 'the second build waited for the first to end')
            (slow_ended,) = [i for i, row in enumerate(noted) if row['event'] == 'end' and row['build'] == A and SLOW in row['pages']]
            self.assertIn(B, [row['build'] for row in noted[:slow_ended] if row['event'] == 'start'])
            runs = [row for row in noted if row['event'] == 'start']
            self.assertEqual(sorted((row['build'], *row['pages']) for row in runs), sorted((build, a) for build in (A, B) for a in self.PAGES))
            for row in runs:
                self.assertEqual(row['cache'], os.path.join(d, 'home', 'cache', row['build']))
                self.assertIn(f"/batches/{row['build']}/project-", row['cwd'])
                self.assertEqual(row['walks'], [row['build']], 'the walk starts its own build measured')
            for build in (A, B):
                self.assertEqual(self.read_in(d, build), sorted(self.PAGES))
                self.assertEqual({w['startup']['chromium'] for w in self.kept(d, build, 'run.json')['workers']}, {build})
            self.assertEqual(self.kept(d, A, 'times.json')['startedAt'], self.kept(d, B, 'times.json')['startedAt'])
            with open(os.path.join(d, 'out', 'pass.json')) as f: idle = json.load(f)['idleCopyMinutes']
            self.assertEqual(idle[B], 0.0, 'the idle figure is told of the build whose page ended last')
            self.assertGreater(idle[A], 0.0)

    def assert_only_the_second_is_lost(self, d, done, why):
        self.assertEqual(done.returncode, 1, done.stderr)
        self.assertIn(why, done.stderr)
        self.assertNotIn(why.replace(B, A), done.stderr)
        self.assertEqual(self.read_in(d, A), sorted(self.PAGES))
        self.assertEqual(glob.glob(os.path.join(d, 'home', 'readings', 'unfinished', '*', B)), [])

    def test_a_page_of_one_build_that_dies_twice_leaves_that_build_alone_without_a_reading(self):
        with tempfile.TemporaryDirectory() as d:
            done, _ = self.a_pass(d, DIES='18515')
            self.assert_only_the_second_is_lost(d, done, f'not every page of {B} was read once')
            self.assertIn('page 18515 was not read', done.stderr)

    def test_a_runtime_that_failed_in_one_build_spoils_that_build_alone(self):
        with tempfile.TemporaryDirectory() as d:
            done, _ = self.a_pass(d, FAILS='18515')
            self.assert_only_the_second_is_lost(d, done, f'the reading in {B} is spoiled')

    def test_a_page_that_crashes_in_one_build_is_read_again_by_it_and_said_under_it_alone(self):
        with tempfile.TemporaryDirectory() as d:
            done, noted = self.a_pass(d, CRASHES='18515')
            self.assertEqual(done.returncode, 1, done.stderr)
            self.assertIn('the browser crashed in the last reading of 18515', done.stderr)
            again = [row for row in noted if row['event'] == 'start' and row['pages'] == [OTHER]]
            self.assertEqual(sorted(row['build'] for row in again), sorted([A, B, B, B]))      # once in the queue each, and twice more in the second
            self.assertEqual({row['walks'][0] == row['build'] for row in again}, {True})
            self.assertEqual([build for build in (A, B) if glob.glob(os.path.join(d, 'home', 'readings', '**', build, 'repeated.json'), recursive=True)
                              and self.kept(d, build, 'repeated.json')], [B])

    def assert_the_second_is_not_prepared(self, **why_not):
        with tempfile.TemporaryDirectory() as d:
            done, noted = self.a_pass(d, **why_not)
            self.assert_only_the_second_is_lost(d, done, f'{B} could not be prepared: not read')
            self.assertEqual({row['build'] for row in noted}, {A})
            self.assertIn('a reading was not kept, so the pass is not scored', done.stderr)

    def test_a_build_whose_page_files_cannot_be_made_is_left_out_and_the_other_is_read(self):
        self.assert_the_second_is_not_prepared(NO_PAGES_OF=B)

    def test_a_build_whose_walk_starts_cannot_be_measured_is_left_out_and_the_other_is_read(self):
        self.assert_the_second_is_not_prepared(NO_WALKS_OF=B)

    def test_a_build_whose_recordings_header_cannot_be_made_is_left_out_and_the_other_is_read(self):
        self.assert_the_second_is_not_prepared(NO_HEADER_OF=B, args=['--record'])


if __name__ == '__main__': unittest.main()
