"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement   (from the repository root)

run_round2_readings.sh run for real, with a `npx` of the tests' own that stands in for Playwright: what it runs, where it files each run, what it refuses to keep."""
import json, os, stat, subprocess, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, 'run_round2_readings.sh')
NEW, OLD = '160.0.8195.19', '159.0.8154.6'

# The stand-in `npx playwright test --project=corpus`: it writes the report and the run summary a run leaves, in the Chromium named by the project's chromium.txt, and logs what it was started with.
FAKE_NPX = '''#!/bin/sh
echo "$(basename "$PWD") $* TREE=${ANNOUNCEMENT_EMULATOR_TREE-unset} FOCUS=${ANNOUNCEMENT_EMULATOR_REPORT_FOCUS-unset} PAGES=$CORPUS_PAGES WORKERS=${WORKERS-unset}" >> "$CALLS"
mkdir -p test-results/announcement-emulator playwright-report
echo '{"suites":[]}' > test-results/report.json
chromium=$(cat chromium.txt)
echo "{\\"workers\\":[{\\"startup\\":{\\"chromium\\":\\"$chromium\\"}}]}" > test-results/announcement-emulator/run.json
exit 1
'''


class RunRound2Readings(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory(); self.addCleanup(self.dir.cleanup)
        root = self.dir.name
        os.makedirs(os.path.join(root, 'bin'))
        npx = os.path.join(root, 'bin', 'npx')
        with open(npx, 'w') as f: f.write(FAKE_NPX)
        os.chmod(npx, os.stat(npx).st_mode | stat.S_IXUSR)
        self.calls, self.out = os.path.join(root, 'calls.log'), os.path.join(root, 'out')

    @staticmethod
    def path_without_atomaut():
        """The host's own `atomaut` is never asked by a test: where a test wants one, it writes its own into bin/."""
        return os.pathsep.join(d for d in os.environ['PATH'].split(os.pathsep) if not os.path.exists(os.path.join(d, 'atomaut')))

    def project(self, name, chromium):
        path = os.path.join(self.dir.name, name); os.makedirs(path)
        with open(os.path.join(path, 'chromium.txt'), 'w') as f: f.write(chromium)
        return path

    def run_script(self, *specs, **extra):
        base = {k: v for k, v in os.environ.items() if not k.startswith('ATOMAUT_') and k != 'WORKERS'}
        env = {**base, 'PATH': os.path.join(self.dir.name, 'bin') + os.pathsep + self.path_without_atomaut(), 'CALLS': self.calls, 'ANNOUNCEMENT_EMULATOR_TREE': 'extension', **extra}
        return subprocess.run(['sh', SCRIPT, self.out, 'pages.json', 'devtools-linux', *specs], capture_output=True, text=True, env=env, timeout=120, cwd=self.dir.name)

    def logged(self):
        with open(self.calls) as f: return f.read().splitlines()

    def test_two_passes_of_both_builds_with_the_devtools_tree_the_pages_and_the_focus_named(self):
        done = self.run_script(f'{NEW}={self.project("p160", NEW)}', f'{OLD}={self.project("p159", OLD)}')
        self.assertEqual(done.returncode, 0, done.stderr)
        pages = os.path.join(self.dir.name, 'pages.json')
        self.assertEqual(self.logged(), [f'{p} playwright test --project=corpus TREE=devtools FOCUS=1 PAGES={pages} WORKERS=unset' for p in ('p160', 'p159', 'p160', 'p159')])
        for build in (NEW, OLD):
            for n in (1, 2):
                d = os.path.join(self.out, 'held-out', build, f'devtools-{n}')
                self.assertEqual(sorted(os.listdir(d)), ['report.json', 'run.json', 'times.json'])
                with open(os.path.join(d, 'times.json')) as f: times = json.load(f)
                self.assertEqual((times['reading'], times['set'], times['chromium'], times['run']), ('devtools-linux', 'held-out', build, n))

    def workers_logged(self, *specs, **extra):
        done = self.run_script(*specs, **extra)
        self.assertEqual(done.returncode, 0, done.stderr)
        return [line.rsplit('WORKERS=', 1)[1] for line in self.logged()]

    def specs(self): return [f'{NEW}={self.project("p160", NEW)}', f'{OLD}={self.project("p159", OLD)}']

    def test_under_budget_run_every_run_takes_the_copies_its_jobs_carry(self):
        self.assertEqual(self.workers_logged(*self.specs(), ATOMAUT_BUDGET_JOBS='5'), ['4'] * 4)

    def board(self, *jobs):
        """An `atomaut` whose n-th ask answers the n-th of `jobs` and every later one the last, and a `sleep` that returns at once."""
        counter = os.path.join(self.dir.name, 'asked')
        cases = ''.join(f'{n}) j={j} ;; ' for n, j in enumerate(jobs[:-1], 1))
        for name, body in (('atomaut', f'echo x >> "{counter}"; case "$(($(wc -l < "{counter}")))" in {cases}*) j={jobs[-1]} ;; esac; echo "{{\\"jobs\\":$j}}"'), ('sleep', 'exit 0')):
            path = os.path.join(self.dir.name, 'bin', name)
            with open(path, 'w') as f: f.write(f'#!/bin/sh\n{body}\n')
            os.chmod(path, 0o755)

    def test_the_board_is_asked_again_before_each_run_and_an_answer_of_none_is_waited_out(self):
        self.board(5, 0, 5)
        self.assertEqual(self.workers_logged(*self.specs(), ATOMAUT_BUDGET_JOBS='5'), ['4'] * 4)

    def test_a_board_that_stops_giving_jobs_ends_the_readings_with_75(self):
        self.board(5, 0)
        done = self.run_script(*self.specs(), ATOMAUT_BUDGET_JOBS='5', BUDGET_WAIT_SECONDS='30')
        self.assertEqual((done.returncode, len(self.logged())), (75, 1), done.stderr)

    def test_an_answer_of_what_is_free_beside_the_lease_does_not_narrow_a_run(self):
        """A11-786: the board's answer counts the reader's own lease, so 2 free beside a lease of 5 does not lower its 4 workers."""
        with open(os.path.join(self.dir.name, 'bin', 'atomaut'), 'w') as f: f.write('#!/bin/sh\necho \'{"jobs":2}\'\n')
        os.chmod(os.path.join(self.dir.name, 'bin', 'atomaut'), 0o755)
        self.assertEqual(self.workers_logged(*self.specs(), ATOMAUT_BUDGET_JOBS='5'), ['4'] * 4)

    def test_the_budgets_memory_is_a_copys_to_each_worker(self):
        self.assertEqual(self.workers_logged(*self.specs(), ATOMAUT_BUDGET_JOBS='6', ATOMAUT_BUDGET_MEMORY=str(8 * 1024 ** 3)), ['3'] * 4)

    def test_the_callers_own_workers_win_whatever_the_budget(self):
        self.assertEqual(self.workers_logged(*self.specs(), ATOMAUT_BUDGET_JOBS='6', WORKERS='1'), ['1'] * 4)

    def test_a_run_in_another_chromium_is_not_kept_and_the_script_says_so(self):
        done = self.run_script(f'{NEW}={self.project("p160", OLD)}')
        self.assertEqual(done.returncode, 1)
        self.assertIn(f'devtools-1 of {NEW} ran in another Chromium build', done.stderr)
        self.assertFalse(os.path.exists(os.path.join(self.out, 'held-out', NEW, 'devtools-1')))

    def test_a_run_that_exists_is_not_made_again(self):
        spec = f'{NEW}={self.project("p160", NEW)}'
        self.run_script(spec); self.run_script(spec)
        self.assertEqual(len(self.logged()), 2)

    def test_no_build_is_refused(self):
        done = self.run_script()
        self.assertEqual(done.returncode, 2)
        self.assertIn('at least one <build>=<project>', done.stderr)


if __name__ == '__main__': unittest.main()
