"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement   (from the repository root)

run_round_readings.sh run for real, with a `npx` of the tests' own that stands in for Playwright: how many workers each run is given (A11-783)."""
import os, stat, subprocess, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(HERE, 'run_round_readings.sh')
BUILD = '160.0.8195.19'

FAKE_NPX = '''#!/bin/sh
echo "$ANNOUNCEMENT_EMULATOR_TREE WORKERS=${WORKERS-unset}" >> "$CALLS"
mkdir -p test-results/announcement-emulator playwright-report
echo '{"suites":[]}' > test-results/report.json
echo "{\\"workers\\":[{\\"startup\\":{\\"chromium\\":\\"$(cat chromium.txt)\\"}}]}" > test-results/announcement-emulator/run.json
'''


class RunRoundReadings(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory(); self.addCleanup(self.dir.cleanup)
        root = self.dir.name
        os.makedirs(os.path.join(root, 'bin'))
        npx = os.path.join(root, 'bin', 'npx')
        with open(npx, 'w') as f: f.write(FAKE_NPX)
        os.chmod(npx, os.stat(npx).st_mode | stat.S_IXUSR)
        self.calls = os.path.join(root, 'calls.log')
        self.project = os.path.join(root, 'p160'); os.makedirs(self.project)
        with open(os.path.join(self.project, 'chromium.txt'), 'w') as f: f.write(BUILD)

    def workers_logged(self, **extra):
        base = {k: v for k, v in os.environ.items() if not k.startswith('ATOMAUT_') and k != 'WORKERS'}
        without = os.pathsep.join(d for d in base['PATH'].split(os.pathsep) if not os.path.exists(os.path.join(d, 'atomaut')))      # the host's own `atomaut` is never asked
        env = {**base, 'PATH': os.path.join(self.dir.name, 'bin') + os.pathsep + without, 'CALLS': self.calls, **extra}
        done = subprocess.run(['sh', SCRIPT, os.path.join(self.dir.name, 'out'), 'held.json', 'fitted.json', f'{BUILD}={self.project}'], capture_output=True, text=True, env=env, timeout=120, cwd=self.dir.name)
        self.assertEqual(done.returncode, 0, done.stderr)
        with open(self.calls) as f: return [line.split('WORKERS=')[1] for line in f.read().splitlines()]

    def test_with_no_budget_every_run_keeps_the_suites_own_count(self):
        self.assertEqual(self.workers_logged(), ['unset'] * 8)      # two rounds of the held-out and the fitted pages, each in both trees

    def test_under_budget_run_every_run_takes_the_copies_its_jobs_carry(self):
        """A11-1090: a job is a core and a copy is more than that, so 3 jobs carry 2."""
        self.assertEqual(self.workers_logged(ATOMAUT_BUDGET_JOBS='3'), ['2'] * 8)

    def test_a_board_that_answers_one_free_beside_a_lease_of_three_keeps_its_copies_on_every_run(self):
        """A11-786: the board's answer counts the reader's own lease; only an answer of none lowers it."""
        with open(os.path.join(self.dir.name, 'bin', 'atomaut'), 'w') as f: f.write('#!/bin/sh\necho \'{"jobs":1}\'\n')
        os.chmod(os.path.join(self.dir.name, 'bin', 'atomaut'), 0o755)
        self.assertEqual(self.workers_logged(ATOMAUT_BUDGET_JOBS='3'), ['2'] * 8)


if __name__ == '__main__': unittest.main()
