"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_own_page_repeat.py'   (from the repository root)

A11-1064: dev_loop.sh and production_exam.sh read a page whose lists contradict its own page once more. The scripts themselves, with a stand-in `npx` that writes what a run of the corpus would."""
import glob, json, os, subprocess, sys, tempfile, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import quiet_monitoring  # noqa: E402,F401
from without_host_records import setUpModule, tearDownModule      # noqa: E402,F401  (unittest calls them: the rounds are not held to this host's fleet records)
import dev_loop as loop
import measure, own_page
import test_dev_loop
from test_own_page import BAD, GOOD, keys_lost, spec

LOST = keys_lost(Tab=160)

BROKEN, SOUND, EMPTY = 'http://127.0.0.9:18654/', 'http://127.0.0.9:18515/', 'http://127.0.0.9:18662/'

# The run of the corpus: a test for each page of $CORPUS_PAGES. BROKEN's reading contradicts its page the first time it is read in a project ($STAND_IN_BAD_TIMES times); EMPTY has no headings, links or graphics.
NPX = '''import json, os, sys
sys.path.insert(0, {here!r})
from test_own_page import BAD, GOOD, NONE, NOTHING_THERE, keys_lost, prediction, spec
listed = json.load(open(os.environ['CORPUS_PAGES']))
listed = listed if isinstance(listed, list) else listed['sample']
with open({log!r}, 'a') as f: f.write(json.dumps([os.path.basename(os.getcwd()), [p['address'] for p in listed]]) + '\\n')
def read(address):
    if os.environ.get('STAND_IN_REPEAT_FAILS') and len(listed) == 1: sys.exit(1)
    if address.endswith(':18662/'): return prediction(NONE, NOTHING_THERE)
    before = sum(address in json.loads(line)[1] and json.loads(line)[0] == os.path.basename(os.getcwd()) for line in open({log!r}))
    bad = keys_lost(Tab=160) if os.environ.get('STAND_IN_LOSES') else BAD
    return bad if address.endswith(':18654/') and before <= int(os.environ.get('STAND_IN_BAD_TIMES', '1')) else GOOD
readings = [(p['address'], read(p['address'])) for p in listed]
os.makedirs('test-results/announcement-emulator', exist_ok=True)
json.dump({{'config': {{'version': '1'}}, 'suites': [{{'specs': [spec(*each) for each in readings]}}]}}, open('test-results/report.json', 'w'))
spoiled = {{'failure': 'SIGKILL'}} if os.environ.get('STAND_IN_REPEAT_SPOILS') and len(listed) == 1 else {{}}
json.dump({{'workers': [{{'startup': {{'chromium': os.path.basename(os.getcwd())}}, **spoiled}}]}}, open('test-results/announcement-emulator/run.json', 'w'))
json.dump({{}}, open('test-results/announcement-emulator/records-0.json', 'w'))
'''


def stand_in(d):
    """The stand-in `npx`, and where it notes each run: [build, pages]."""
    script, log = os.path.join(d, 'npx.py'), os.path.join(d, 'runs.log')
    with open(script, 'w') as f: f.write(NPX.format(here=HERE, log=log))
    return f'exec "{sys.executable}" "{script}"', log


def runs(log):
    with open(log) as f: return [json.loads(line) for line in f]


def load(*path):
    with open(os.path.join(*path), encoding='utf-8') as f: return json.load(f)


def readings_of(report): return {a: own_page.prediction_in(s) for a, s in own_page.specs(report)}


class DevLoop(unittest.TestCase):
    A = test_dev_loop.A

    def a_pass(self, d, pages=(BROKEN, SOUND, EMPTY), args=(), only=False, **env):
        """A pass of one build in one batch: (what it did, its runs, the folder of the build's reading)."""
        npx, log = stand_in(d)
        real = test_dev_loop.write_fake
        listed = os.path.join(d, 'listed.json')
        with open(listed, 'w') as f: json.dump([{'address': a} for a in pages], f)
        def fake(directory, name, body):
            # own_page.py and the joining of the batches are the real ones, and the pass's list of pages is this test's
            if name == 'python3': body = f'case "$1 $2" in */own_page.py\\ *|*/dev_loop.py\\ merge|*/dev_loop.py\\ whole) exec "{sys.executable}" "$@" ;; */dev_loop.py\\ pages) cp "{listed}" "$3"; exit 0 ;; esac\n' + body
            real(directory, name, body)
        with mock.patch.object(test_dev_loop, 'write_fake', fake):
            host = test_dev_loop.DevPages.__new__(test_dev_loop.OneReadingHeldBack)
            if only: host.a_before(d)
            done = host.whole_pass(d, npx=npx, pages_to_a_batch=pages, batches=1, args=args, how=test_dev_loop.HOW if only else test_dev_loop.A_PASS, DEV_LOOP_BUILDS=f'{self.A}=1', **env)
        self.assertEqual(done.returncode, 0, done.stderr)
        (kept,) = glob.glob(os.path.join(d, 'home', 'readings', 'pass-*', self.A))
        return done, runs(log), kept

    def test_a_page_that_contradicts_itself_is_read_once_more_alone_and_the_second_reading_is_kept(self):
        with tempfile.TemporaryDirectory() as d:
            done, made, kept = self.a_pass(d)
            self.assertEqual([pages for _, pages in made], [[BROKEN, SOUND, EMPTY], [BROKEN]])
            self.assertEqual(readings_of(load(kept, 'report.json')), {BROKEN: GOOD, SOUND: GOOD, EMPTY: readings_of(load(kept, 'report.json'))[EMPTY]})
            self.assertEqual(len(load(kept, 'run.json')['workers']), 2)
            self.assertEqual([(r['address'], r['valid']) for r in load(kept, 'repeated.json')], [(BROKEN, True)])
            with open(os.path.join(d, 'out', 'dev-figure.txt')) as f: self.assertIn('Readings repeated: 1 (18654)', f.read())

    def test_a_page_that_truly_has_no_headings_links_or_graphics_is_read_once(self):
        with tempfile.TemporaryDirectory() as d:
            done, made, kept = self.a_pass(d, pages=(EMPTY,))
            self.assertEqual([pages for _, pages in made], [[EMPTY]])
            self.assertEqual(load(kept, 'repeated.json'), [])
            with open(os.path.join(d, 'out', 'dev-figure.txt')) as f: said = f.read()
        self.assertIn('Readings repeated: 0', said); self.assertNotIn('Not read', said)

    def test_a_page_that_contradicts_itself_twice_is_read_twice_and_named_as_not_read(self):
        with tempfile.TemporaryDirectory() as d:
            done, made, kept = self.a_pass(d, STAND_IN_BAD_TIMES='5')
            self.assertEqual([pages for _, pages in made], [[BROKEN, SOUND, EMPTY], [BROKEN]])
            with open(os.path.join(d, 'out', 'dev-figure.txt')) as f: self.assertIn('Not read, by name: 18654', f.read())

    def test_a_lost_reading_that_recovers_has_its_second_reading_scored(self):
        with tempfile.TemporaryDirectory() as d:
            done, made, kept = self.a_pass(d, STAND_IN_LOSES='1')
            self.assertEqual([pages for _, pages in made], [[BROKEN, SOUND, EMPTY], [BROKEN]])
            self.assertEqual(readings_of(load(kept, 'report.json'))[BROKEN], GOOD)
            self.assertEqual([(r['address'], r['reasons'], r['valid']) for r in load(kept, 'repeated.json')], [(BROKEN, ['160 Tab presses were not heard'], True)])
            with open(os.path.join(d, 'out', 'dev-figure.txt')) as f: self.assertNotIn('Not read', f.read())

    def test_a_reading_lost_twice_is_read_no_third_time_and_is_named(self):
        with tempfile.TemporaryDirectory() as d:
            done, made, kept = self.a_pass(d, STAND_IN_LOSES='1', STAND_IN_BAD_TIMES='5')
            self.assertEqual([pages for _, pages in made], [[BROKEN, SOUND, EMPTY], [BROKEN]])
            self.assertEqual(readings_of(load(kept, 'report.json'))[BROKEN], LOST)
            with open(os.path.join(d, 'out', 'dev-figure.txt')) as f: said = f.read()
        self.assertIn('Not read, by name: 18654', said); self.assertIn('18654: 160 Tab presses were not heard', said)

    def test_a_repeat_that_fails_costs_its_pages_and_not_the_reading(self):
        with tempfile.TemporaryDirectory() as d:
            done, made, kept = self.a_pass(d, STAND_IN_REPEAT_FAILS='1')
            self.assertEqual(sorted(readings_of(load(kept, 'report.json'))), sorted([BROKEN, SOUND, EMPTY]))
            self.assertEqual(readings_of(load(kept, 'report.json'))[BROKEN], BAD)
            self.assertIn('the repeat in', done.stderr)
            with open(os.path.join(d, 'out', 'dev-figure.txt')) as f: self.assertIn('Not read, by name: 18654', f.read())

    def test_a_repeat_whose_runtime_was_killed_is_dropped_and_the_reading_is_kept(self):
        with tempfile.TemporaryDirectory() as d:
            done, _, kept = self.a_pass(d, STAND_IN_REPEAT_SPOILS='1')
            self.assertEqual(readings_of(load(kept, 'report.json'))[BROKEN], BAD)
            self.assertEqual(len(load(kept, 'run.json')['workers']), 1)
            self.assertIn('the repeat in', done.stderr)

    def test_a_pass_of_a_few_pages_says_its_repeats_too(self):
        with tempfile.TemporaryDirectory() as d:
            self.a_pass(d, args=('--only', '18527'), only=True)      # a page of the committed rounds, which the script asks for; the run reads this test's own
            with open(os.path.join(d, 'out', 'only-pages.txt')) as f: self.assertIn('Readings repeated: 1 (18654)', f.read())

    def test_a_replay_of_the_recorded_batches_takes_the_second_reading(self):
        """replay_pass.py joins the batches in name order, and the measure takes a page's last test."""
        with tempfile.TemporaryDirectory() as d:
            _, _, kept = self.a_pass(d, args=('--record',))
            batches = sorted(glob.glob(os.path.join(kept, 'batches', '*', '')))
            self.assertEqual([os.path.basename(os.path.normpath(b)) for b in batches], ['pages-000', 'repeat'])
            report, _ = loop.merge_runs([load(b, 'report.json') for b in batches], [load(b, 'run.json') for b in batches])
        self.assertEqual([own_page.prediction_in(s) for a, s in own_page.specs(report) if a == BROKEN], [GOOD])


class ProductionExam(unittest.TestCase):
    BUILD = '160'

    def read(self, d, **env):
        exam, bin_dir = os.path.join(d, 'exam'), os.path.join(d, 'bin')
        os.makedirs(os.path.join(exam, 'projects', self.BUILD)); os.makedirs(bin_dir)
        with open(os.path.join(exam, 'frozen-pages-real.json'), 'w') as f: json.dump({'sample': [{'address': a, 'url': a} for a in (BROKEN, SOUND)]}, f)
        with open(os.path.join(exam, 'serve.json'), 'w') as f: json.dump({'bind': '127.0.0.9', 'pages': []}, f)
        with open(os.path.join(d, 'frozen-pages.json'), 'w') as f: json.dump({'sample': [{'address': a} for a in (BROKEN, SOUND)]}, f)
        npx, log = stand_in(d)
        test_dev_loop.write_fake(bin_dir, 'npx', npx)
        # the copy's memory limit is test_copy_limit.py's: here the run is made as it is
        test_dev_loop.write_fake(bin_dir, 'python3', f'case "$1 $2" in */copy_limit.py\\ run) shift 7; exec "$@" ;; esac\nexec "{sys.executable}" "$@"')
        clean = {k: v for k, v in os.environ.items() if k not in ('EXAM', 'FROZEN_RECORDS_DIR', 'PASS_SCOPE_MAIN', 'SHARDS')}
        done = subprocess.run(['sh', os.path.join(HERE, 'production_exam.sh'), 'in-scope', 'frozen', self.BUILD, '1', ''], capture_output=True, text=True, timeout=120,
                              env={**clean, 'HOME': d, 'FROZEN_HOME': exam, 'EXAM_RESULTS': d, 'PATH': f'{bin_dir}:{os.environ["PATH"]}', **env})
        self.assertEqual(done.returncode, 0, done.stderr)
        return done, runs(log), os.path.join(exam, 'readings', 'frozen', self.BUILD)

    def test_the_page_is_read_again_and_the_repeat_is_said_and_kept_without_the_address(self):
        with tempfile.TemporaryDirectory() as d:
            done, made, kept = self.read(d)
            self.assertEqual([pages for _, pages in made], [[BROKEN, SOUND], [BROKEN]])
            self.assertIn('Readings repeated: 1 (18654)', done.stdout)
            self.assertEqual([r['address'] for r in load(kept, 'repeated.json')], ['http://capture-host:18654/'])
            self.assertEqual(readings_of(load(kept, 'report.json')), {'http://capture-host:18654/': GOOD, 'http://capture-host:18515/': GOOD})
            self.assertEqual(len(load(kept, 'run.json')['workers']), 2)

    def test_a_lost_reading_that_recovers_has_its_second_reading_kept(self):
        with tempfile.TemporaryDirectory() as d:
            done, made, kept = self.read(d, STAND_IN_LOSES='1')
            self.assertEqual([pages for _, pages in made], [[BROKEN, SOUND], [BROKEN]])
            self.assertEqual(readings_of(load(kept, 'report.json'))['http://capture-host:18654/'], GOOD)
            self.assertNotIn('Not read', done.stdout)

    def test_a_reading_lost_twice_is_named_and_read_no_third_time(self):
        with tempfile.TemporaryDirectory() as d:
            done, made, kept = self.read(d, STAND_IN_LOSES='1', STAND_IN_BAD_TIMES='5')
            self.assertEqual([pages for _, pages in made], [[BROKEN, SOUND], [BROKEN]])
            self.assertIn('Not read, by name: 18654', done.stdout)

    def test_a_repeat_that_fails_costs_its_pages_and_not_the_exam_s_reading(self):
        with tempfile.TemporaryDirectory() as d:
            done, _, kept = self.read(d, STAND_IN_REPEAT_FAILS='1')
            self.assertIn('the repeat in 160 was not kept', done.stdout)
            self.assertIn('Not read, by name: 18654', done.stdout)
            self.assertEqual(readings_of(load(kept, 'report.json'))['http://capture-host:18654/'], BAD)

    def test_the_results_take_the_repeats_of_each_reading_scored(self):
        """`score`, with what reads and scores the sides stood in for."""
        with tempfile.TemporaryDirectory() as d:
            _, _, kept = self.read(d)
            with open(os.path.join(HERE, 'production_exam.sh'), encoding='utf-8') as f: script = f.read()
            functions = script[script.index('keep_repeated() {'):script.index('\ncommand="${1:?build, read or score}"')]
            exam = os.path.join(d, 'exam')
            stubs = ('set -eu\nstamp() { :; }; walk_suffix() { :; }; scored_sides() { echo "frozen live"; }; score_side() { :; }; python3() { :; }; sh() { :; }\n'
                     f'HOME_DIR="{exam}"; MW="{d}"; HERE="{HERE}"; EXAM=x; LINUX=devtools-linux; BUILDS="{self.BUILD}=1"\n')
            subprocess.run(['sh', '-c', f'{stubs}{functions}\nscore "{d}/pages.json" "{d}/out"'], check=True, capture_output=True)
            results = os.path.join(exam, 'score', 'results')
            self.assertEqual(os.listdir(results), [f'repeated-frozen-{self.BUILD}.json'])
            self.assertEqual(load(results, f'repeated-frozen-{self.BUILD}.json'), load(kept, 'repeated.json'))


if __name__ == '__main__': unittest.main()
