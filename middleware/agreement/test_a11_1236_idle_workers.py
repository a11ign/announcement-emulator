"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_a11_1236_idle_workers.py'   (from the repository root)

A11-1236: a reading of fewer pages than workers is kept by every script and workflow that keeps a run, and by a joined pass of dev_loop.sh. A11-1212 did this for the exam (test_a11_1212_idle_workers.py)."""
import json, os, re, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import quiet_monitoring  # noqa: E402,F401
from without_host_records import setUpModule, tearDownModule      # noqa: E402,F401  (unittest calls them)
import dev_loop, test_dev_loop, test_frozen_pages
from test_a11_1212_idle_workers import BUILD, IDLE, OTHER, report_of, run_of, worker

ROOT = os.path.abspath(os.path.join(HERE, '..', '..'))
ONE_PAGE = (report_of(0), run_of(worker(), IDLE, IDLE, IDLE))
ANOTHER_BUILD = (report_of(0, 1), run_of(worker(), worker(OTHER), IDLE, IDLE))


def dump(path, value):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w') as f: json.dump(value, f)


def stand_in(d, report, run):
    """An `npx` that leaves this report and this run summary, as a run of the corpus does."""
    dump(os.path.join(d, 'made', 'report.json'), report); dump(os.path.join(d, 'made', 'run.json'), run)
    os.makedirs(os.path.join(d, 'bin'))
    test_dev_loop.write_fake(os.path.join(d, 'bin'), 'npx', f'mkdir -p test-results/announcement-emulator; cp "{d}/made/report.json" test-results/; cp "{d}/made/run.json" test-results/announcement-emulator/')
    return {**{k: v for k, v in os.environ.items() if not k.startswith('ATOMAUT_') and k != 'WORKERS'}, 'PATH': os.path.join(d, 'bin') + os.pathsep + os.environ['PATH']}


class TheReadingScripts(unittest.TestCase):
    SCRIPTS = {'run_build_readings.sh': (lambda d, spec: [f'{d}/out', spec], f'out/{BUILD}/extension-1'),
               'run_devtools_build_readings.sh': (lambda d, spec: [f'{d}/out', spec], f'out/{BUILD}/devtools-1'),
               'run_round_readings.sh': (lambda d, spec: [f'{d}/out', 'held.json', 'fitted.json', spec], f'out/held-out/{BUILD}/extension-1'),
               'run_round2_readings.sh': (lambda d, spec: [f'{d}/out', 'pages.json', 'devtools-linux', spec], f'out/held-out/{BUILD}/devtools-1')}

    def read(self, script, report, run):
        arguments, kept = self.SCRIPTS[script]
        with tempfile.TemporaryDirectory() as d:
            env = stand_in(d, report, run)
            os.mkdir(os.path.join(d, 'project'))
            # by a relative path, as the scripts' headers write it: they change folder before they check the run
            done = subprocess.run(['sh', os.path.relpath(os.path.join(HERE, script), d), *arguments(d, f'{BUILD}={d}/project')], capture_output=True, text=True, env=env, cwd=d, timeout=120)
            return done, os.path.exists(os.path.join(d, kept, 'run.json'))

    def test_a_run_of_one_page_and_four_workers_is_kept(self):
        for script in self.SCRIPTS:
            done, kept = self.read(script, *ONE_PAGE)
            self.assertEqual((done.returncode, kept), (0, True), f'{script}: {done.stderr}')

    def test_a_run_whose_busy_worker_names_another_build_is_not_kept(self):
        for script in self.SCRIPTS:
            done, kept = self.read(script, *ANOTHER_BUILD)
            self.assertEqual((done.returncode, kept), (1, False), f'{script}: {done.stderr}')
            self.assertIn('ran in another Chromium build (or none): not kept', done.stderr)


class TheFrozenReading(test_frozen_pages.Base):
    def read(self, report, run):
        env = stand_in(self.root, report, run)
        os.makedirs(self.path('home', 'projects', BUILD))
        pages = self.write('frozen-pages.json', test_frozen_pages.fp.frozen_pages(test_frozen_pages.DEV, test_frozen_pages.SERVED)[0])
        env |= {'FROZEN_HOME': self.path('home'), 'DEV_LOOP_BUILDS': f'{BUILD}=1', 'WORKERS': '4'}
        done = subprocess.run(['sh', os.path.join(HERE, 'frozen_pages.sh'), 'read', 'live', pages], env=env, capture_output=True, text=True, timeout=120)
        return done, os.path.exists(self.path('home', 'readings', 'live', BUILD, 'run.json'))

    def test_a_reading_of_one_page_and_four_workers_is_kept(self):
        done, kept = self.read(*ONE_PAGE)
        self.assertEqual((done.returncode, kept), (0, True), done.stderr)

    def test_a_reading_whose_busy_worker_names_another_build_is_not_kept(self):
        done, kept = self.read(*ANOTHER_BUILD)
        self.assertEqual((done.returncode, kept), (1, False), done.stderr)


WORKFLOWS = ('agreement-round.yml', 'devtools-source-agreement.yml', 'playwright-versions-agreement.yml')


def workflow(name):
    with open(os.path.join(ROOT, '.github', 'workflows', name), encoding='utf-8') as f: return f.read()


class TheWorkflows(unittest.TestCase):
    def check(self, name, report, run):
        """The workflow's own check line, over a run laid out where its step has it: in test-results, or kept in a folder."""
        (line,) = [line.strip() for line in workflow(name).splitlines() if 'ran_in_build.py' in line]
        with tempfile.TemporaryDirectory() as d:
            kept = name != 'agreement-round.yml'
            folder = os.path.join(d, 'kept' if kept else 'test-results')
            dump(os.path.join(folder, 'report.json'), report); dump(os.path.join(folder, 'run.json' if kept else os.path.join('announcement-emulator', 'run.json')), run)
            env = {**os.environ, 'GITHUB_WORKSPACE': ROOT, 'build': BUILD, 'CHROMIUM': BUILD, 'run': folder, 'dest': folder}
            return subprocess.run(['bash', '-eo', 'pipefail', '-c', line], capture_output=True, text=True, cwd=d, env=env)

    def test_each_keeps_a_run_of_one_page_and_four_workers(self):
        for name in WORKFLOWS:
            done = self.check(name, *ONE_PAGE)
            self.assertEqual(done.returncode, 0, f'{name}: {done.stderr}')

    def test_each_fails_on_a_busy_worker_in_another_build(self):
        for name in WORKFLOWS:
            done = self.check(name, *ANOTHER_BUILD)
            self.assertEqual(done.returncode, 1, name)
            self.assertIn('reports another Chromium build', done.stderr)

    def test_each_installs_the_package_and_runs_the_command_that_this_repository_makes(self):
        with open(os.path.join(ROOT, 'middleware', 'package.json'), encoding='utf-8') as f: package = json.load(f)
        tarball = package['name'].lstrip('@').replace('/', '-') + '-*.tgz'
        for name in WORKFLOWS:
            text = workflow(name)
            self.assertEqual(set(re.findall(r'(a11ign-[a-z-]+-\*\.tgz)', text)), {tarball}, name)
            self.assertEqual(set(re.findall(r'npx (\S+) install\b(?! chromium)', text)) - {'playwright'}, set(package['bin']), name)


class AJoinedPass(unittest.TestCase):
    def joined(self, *batches):
        with tempfile.TemporaryDirectory() as d:
            folders = []
            for n, (report, run) in enumerate(batches):
                folders.append(os.path.join(d, f'pages-{n:03}'))
                dump(os.path.join(folders[-1], 'report.json'), report); dump(os.path.join(folders[-1], 'run.json'), run)
            dev_loop.merge_folders(folders, os.path.join(d, 'results'))
            with open(os.path.join(d, 'results', 'announcement-emulator', 'run.json')) as f: return [w['startup']['chromium'] for w in json.load(f)['workers']]

    def test_an_idle_worker_of_one_batch_is_left_out(self):
        self.assertEqual(self.joined((report_of(0, 1), run_of(worker(), worker())), (report_of(1, shard='two'), run_of(IDLE, worker()))), [BUILD] * 3)

    def test_a_worker_with_a_test_and_no_build_stays_to_be_refused(self):
        self.assertEqual(self.joined((report_of(0, 1), run_of(worker(), IDLE))), [BUILD, None])


if __name__ == '__main__': unittest.main()
