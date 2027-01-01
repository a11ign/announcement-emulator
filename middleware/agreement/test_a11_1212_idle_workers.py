"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_a11_1212_idle_workers.py'   (from the repository root)

A11-1212: a reading of fewer pages than workers is kept. A worker that had no test never had a browser, and is no "other Chromium build"."""
import json, os, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import quiet_monitoring  # noqa: E402,F401
from without_host_records import setUpModule, tearDownModule      # noqa: E402,F401  (unittest calls them)
import merge_shards, ran_in_build
import test_dev_loop
import test_production_exam_6 as six

BUILD, OTHER = '160', '159'
SCRIPT = os.path.join(HERE, 'ran_in_build.py')
REFUSAL = 'the reading in 160 ran in another Chromium build (or none): not kept'


def worker(chromium=BUILD, **more): return {'startup': {'chromium': chromium}, **more}


def report_of(*indexes, shard='shard-1'):
    """A report with one test for each index, its result filed under that `parallelIndex` (None: the result does not say). Each shard walks pages of its own."""
    specs = [{'title': f'keyboard walk of http://{n}.{shard}.example/', 'tests': [{'results': [{} if i is None else {'parallelIndex': i}]}]} for n, i in enumerate(indexes)]
    return {'config': {'version': '1'}, 'suites': [{'suites': [{'specs': specs}]}]}


def run_of(*workers): return {'workers': list(workers)}


IDLE = worker(None)


class TheRule(unittest.TestCase):
    def kept(self, report, *workers): return ran_in_build.ran_in(report, run_of(*workers), BUILD)

    def test_a_worker_with_no_test_is_not_another_build(self):
        self.assertTrue(self.kept(report_of(0, 1), worker(), worker(), IDLE, IDLE))

    def test_an_idle_worker_may_stand_before_one_that_read(self):
        self.assertTrue(self.kept(report_of(1), IDLE, worker()))

    def test_a_worker_whose_browser_crashed_before_it_was_named_has_a_test_and_is_refused(self):
        self.assertFalse(self.kept(report_of(0, 1), worker(), IDLE))

    def test_another_build_is_refused_with_or_without_a_test(self):
        self.assertFalse(self.kept(report_of(0, 1), worker(), worker(OTHER)))
        self.assertFalse(self.kept(report_of(0), worker(), worker(OTHER)))

    def test_a_run_where_no_worker_names_the_build_is_refused(self):
        self.assertFalse(self.kept(report_of(), IDLE, IDLE))
        self.assertFalse(self.kept(report_of()))

    def test_a_worker_that_failed_and_names_no_build_is_refused(self):
        self.assertFalse(self.kept(report_of(0), worker(), worker(None, failure='did not boot')))

    def test_a_report_that_does_not_say_which_worker_ran_a_result_excuses_nobody(self):
        self.assertFalse(self.kept(report_of(0, None), worker(), IDLE))

    def test_a_run_with_no_report_excuses_nobody(self):
        self.assertFalse(self.kept(None, worker(), IDLE))
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(os.path.join(d, 'announcement-emulator'))
            with open(os.path.join(d, 'announcement-emulator', 'run.json'), 'w') as f: json.dump(run_of(worker()), f)
            self.assertEqual(subprocess.run([sys.executable, SCRIPT, d, BUILD]).returncode, 0)
            self.assertEqual(subprocess.run([sys.executable, SCRIPT, d, OTHER]).returncode, 1)


# The run of the corpus with 4 workers: page n is read by worker n % 4, and a worker with no page names no build, as the reporter writes it. $STAND_IN_OTHER_BUILD makes the last batch's second worker name that build.
NPX = '''import json, os, sys
sys.path.insert(0, {here!r})
from test_own_page import GOOD, spec
listed = json.load(open(os.environ['CORPUS_PAGES']))
listed = listed if isinstance(listed, list) else listed['sample']
def read(n, address):
    made = spec(address, GOOD)
    made['tests'][0]['results'][0]['parallelIndex'] = n % 4
    return made
def startup(i):
    if i >= len(listed): return None
    return os.environ.get('STAND_IN_OTHER_BUILD') if i == 1 and len(listed) < 4 and 'STAND_IN_OTHER_BUILD' in os.environ else os.path.basename(os.getcwd())
os.makedirs('test-results/announcement-emulator', exist_ok=True)
json.dump({{'config': {{'version': '1'}}, 'suites': [{{'specs': [read(n, p['address']) for n, p in enumerate(listed)]}}]}}, open('test-results/report.json', 'w'))
json.dump({{'workers': [{{'startup': {{'chromium': startup(i)}}}} for i in range(4)]}}, open('test-results/announcement-emulator/run.json', 'w'))
'''


class TheExamScript(unittest.TestCase):
    """27 pages read with 4 workers in one shard: a batch of 25, and a last batch of 2."""

    def read(self, d, **env):
        exam, bin_dir = os.path.join(d, 'exam'), os.path.join(d, 'bin')
        os.makedirs(os.path.join(exam, 'projects', BUILD)); os.makedirs(bin_dir)
        pages = [f'http://127.0.0.9:{18500 + n}/' for n in range(27)]
        with open(os.path.join(exam, 'frozen-pages-real.json'), 'w') as f: json.dump({'sample': [{'address': a, 'url': a} for a in pages]}, f)
        with open(os.path.join(exam, 'serve.json'), 'w') as f: json.dump({'bind': '127.0.0.9', 'pages': []}, f)
        with open(os.path.join(d, 'frozen-pages.json'), 'w') as f: json.dump({'sample': [{'address': a} for a in pages]}, f)
        script = os.path.join(d, 'npx.py')
        with open(script, 'w') as f: f.write(NPX.format(here=HERE))
        test_dev_loop.write_fake(bin_dir, 'npx', f'exec "{sys.executable}" "{script}"')
        # the copy's memory limit is test_copy_limit.py's: here the run is made as it is
        test_dev_loop.write_fake(bin_dir, 'python3', f'case "$1 $2" in */copy_limit.py\\ run) shift 7; exec "$@" ;; esac\nexec "{sys.executable}" "$@"')
        dropped = ('EXAM', 'FROZEN_RECORDS_DIR', 'PASS_SCOPE_MAIN', 'SHARDS', 'ATOMAUT_BUDGET_JOBS', 'ATOMAUT_BUDGET_MEMORY')
        clean = {k: v for k, v in os.environ.items() if k not in dropped}
        done = subprocess.run(['sh', os.path.join(HERE, 'production_exam.sh'), 'in-scope', 'frozen', BUILD, '4', ''], capture_output=True, text=True, timeout=120,
                              env={**clean, 'HOME': d, 'FROZEN_HOME': exam, 'EXAM_RESULTS': d, 'PATH': f'{bin_dir}:{os.environ["PATH"]}', **env})
        return done, os.path.join(exam, 'readings', 'frozen', BUILD)

    def test_a_last_batch_of_fewer_pages_than_workers_is_kept(self):
        with tempfile.TemporaryDirectory() as d:
            done, kept = self.read(d)
            self.assertEqual(done.returncode, 0, done.stderr)
            with open(os.path.join(kept, 'run.json')) as f: workers = json.load(f)['workers']
            self.assertEqual([w['startup']['chromium'] for w in workers], [BUILD] * 6)
            with open(os.path.join(kept, 'report.json')) as f: self.assertEqual(sum(len(s['specs']) for s in json.load(f)['suites']), 27)

    def test_a_last_batch_in_another_build_is_not_kept(self):
        with tempfile.TemporaryDirectory() as d:
            done, kept = self.read(d, STAND_IN_OTHER_BUILD=OTHER)
            self.assertNotEqual(done.returncode, 0)
            self.assertIn(REFUSAL, done.stderr)
            self.assertFalse(os.path.exists(kept))


class TheWorkflow(unittest.TestCase):
    def step(self, *builds_of_workers):
        """The workflow's own reading step over a shard of one page, with `npx` stood in for."""
        run = six.reading_step().replace('${{ matrix.build.build }}', six.BUILD).replace('${{ matrix.shard }}', '1')
        with tempfile.TemporaryDirectory() as d:
            os.mkdir(os.path.join(d, 'project')); os.mkdir(os.path.join(d, 'bin'))
            with open(os.path.join(d, 'report.json'), 'w') as f: json.dump(report_of(0), f)
            with open(os.path.join(d, 'run.json'), 'w') as f: json.dump(run_of(*map(worker, builds_of_workers)), f)
            test_dev_loop.write_fake(os.path.join(d, 'bin'), 'npx', 'mkdir -p test-results/announcement-emulator; cp "$RUNNER_TEMP/report.json" test-results/; cp "$RUNNER_TEMP/run.json" test-results/announcement-emulator/')
            env = {'PATH': os.path.join(d, 'bin') + os.pathsep + os.environ['PATH'], 'EXAM': 'production-exam-6', 'SHARDS': '4', 'RUNNER_TEMP': d, 'GITHUB_WORKSPACE': six.ROOT, 'RECORD': ''}
            done = subprocess.run(['bash', '-eo', 'pipefail', '-c', run], capture_output=True, text=True, cwd=six.ROOT, env=env)
            return done, os.path.exists(os.path.join(d, 'runs', 'held-out', six.BUILD, 'devtools-1', 'run.json'))

    def test_a_shard_of_one_page_with_two_workers_is_kept(self):
        done, kept = self.step(six.BUILD, None)
        self.assertEqual((done.returncode, kept), (0, True), done.stderr)

    def test_another_build_fails_the_step(self):
        done, kept = self.step(OTHER, None)
        self.assertEqual((done.returncode, kept), (1, False), done.stderr)


class TheMerge(unittest.TestCase):
    def merged(self, second_report, second_run):
        with tempfile.TemporaryDirectory() as d:
            shards = (('shard-1', report_of(0, 1), run_of(worker(), worker())), ('shard-2', second_report, second_run))
            for name, report, run in shards:
                folder = os.path.join(d, name, 'held-out', BUILD, 'devtools-1'); os.makedirs(folder)
                times = {'reading': 'devtools-linux', 'set': 'held-out', 'chromium': BUILD, 'run': 1, 'startedAt': 'a', 'finishedAt': 'b'}
                for file, value in (('report.json', report), ('run.json', run), ('times.json', times)):
                    with open(os.path.join(folder, file), 'w') as f: json.dump(value, f)
            return merge_shards.merge(d)[(BUILD, 'devtools-1')][1]

    def test_a_shard_with_an_idle_worker_joins_one_without_and_the_idle_worker_is_left_out(self):
        run = self.merged(report_of(1, shard='shard-2'), run_of(IDLE, worker()))
        self.assertEqual([w['startup']['chromium'] for w in run['workers']], [BUILD] * 3)

    def test_a_failed_worker_keeps_its_place_in_its_shard(self):
        run = self.merged(report_of(1, shard='shard-2'), run_of(IDLE, worker(failure='runtime exited')))
        self.assertEqual(run['failures'], [{'shard': 'shard-2', 'worker': 1, 'failure': 'runtime exited'}])

    def test_a_worker_with_a_test_and_no_build_is_still_a_disagreement(self):
        with self.assertRaisesRegex(ValueError, 'disagree on the Chromium build'): self.merged(report_of(0, 1, shard='shard-2'), run_of(worker(), IDLE))


if __name__ == '__main__': unittest.main()
