"""A11-824: the sixth production exam. python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_production_exam_6.py'   (from the repository root)"""
import glob, json, os, subprocess, tempfile, unittest

import quiet_monitoring  # noqa: F401
import test_production_exam_5 as five

ROOT = os.path.realpath(os.path.join(os.path.dirname(__file__), '..', '..'))
BUILD = '160.0.8195.19'
# `npx playwright test` as the reading step calls it: it notes the step plans it was given and leaves the two reports the step goes on to read
NPX = f'''#!/bin/sh
printf '%s' "${{AE_SWEEP_PLANS-unset}}" > "$RUNNER_TEMP/plans-seen"
mkdir -p test-results/announcement-emulator
echo '{{}}' > test-results/report.json
echo '{{"workers": [{{"startup": {{"chromium": "{BUILD}"}}}}]}}' > test-results/announcement-emulator/run.json
'''


def reading_step():
    return next(s['run'] for s in five.Registered().workflow()['jobs']['reading']['steps'] if 'shard_pages.py' in s.get('run', ''))


def step_plans_of_the_macos_reading(exam):
    """What AE_SWEEP_PLANS holds for the reading when the workflow's own step is run for `exam`, with `npx` stood in for."""
    run = reading_step().replace('${{ matrix.build.build }}', BUILD).replace('${{ matrix.shard }}', '1')
    with tempfile.TemporaryDirectory() as d:
        os.mkdir(os.path.join(d, 'project'))
        os.mkdir(os.path.join(d, 'bin'))
        with open(os.path.join(d, 'bin', 'npx'), 'w', encoding='utf-8') as f: f.write(NPX)
        os.chmod(os.path.join(d, 'bin', 'npx'), 0o755)
        env = {'PATH': os.path.join(d, 'bin') + os.pathsep + os.environ['PATH'], 'EXAM': exam, 'SHARDS': '4', 'RUNNER_TEMP': d, 'GITHUB_WORKSPACE': ROOT, 'RECORD': ''}
        done = subprocess.run(['bash', '-eo', 'pipefail', '-c', run], capture_output=True, text=True, cwd=ROOT, env=env)
        if done.returncode: raise AssertionError(done.stderr)
        with open(os.path.join(d, 'plans-seen'), encoding='utf-8') as f: return f.read()


class RegisteredSix(unittest.TestCase):
    def test_exam_6_freezes_56_pages_at_least_44_taken_in_turn_and_read_at_1920x1009(self):
        code = "import production_exam as pe, inspect; print(pe.MOST, pe.FEWEST_FROZEN, inspect.signature(pe.take_first_passing).parameters['interleave'].default, pe.WINDOW)"
        self.assertEqual(five.in_exam('production-exam-6', code), '56 44 True (1920, 1009)')

    def test_the_workflow_starts_on_exam_6s_stamp_and_its_name_check_lets_it_through(self):
        it = five.Registered()
        self.assertIn('middleware/results/production-exam-6/macos-run.txt', it.workflow()[True]['push']['paths'])
        self.assertEqual(it.run_name_check('production-exam-6'), (0, 'exam=production-exam-6\n'))

    def test_the_macos_reading_is_given_the_committed_step_plans_when_the_exam_has_them(self):
        self.assertEqual(step_plans_of_the_macos_reading('production-exam-6'), os.path.join(ROOT, 'middleware', 'results', 'production-exam-6', 'sweep-plans.json'))

    def test_the_macos_reading_of_an_exam_with_no_step_plans_is_given_none(self):
        self.assertEqual(step_plans_of_the_macos_reading('production-exam-5'), 'unset')

    def opened_on_macos(self, exam):
        """The addresses the reading step deals into its shards: its own lines up to the dealing, run from the repository root."""
        run = reading_step()
        dealing = run[:run.index('export ANNOUNCEMENT_EMULATOR_TREE')]
        with tempfile.TemporaryDirectory() as d:
            done = subprocess.run(['sh', '-ec', dealing], capture_output=True, text=True, cwd=ROOT, env={'PATH': os.environ['PATH'], 'EXAM': exam, 'SHARDS': '4', 'RUNNER_TEMP': d})
            self.assertEqual(done.returncode, 0, done.stderr)
            found = []
            for shard in glob.glob(os.path.join(d, 'shards', 'shard-*.json')):
                with open(shard, encoding='utf-8') as f: found += [p['address'] for p in json.load(f)['sample']]
        return found

    def test_macos_opens_the_live_pages_of_an_exam_that_lists_copies(self):
        found = self.opened_on_macos('production-exam-5')
        self.assertEqual(len(found), 38)
        self.assertEqual([a for a in found if 'capture-host' in a or not a.startswith('https://')], [])

    def test_macos_still_opens_the_listed_addresses_of_an_exam_that_lists_live_ones(self):
        with open(os.path.join(os.path.dirname(__file__), '..', 'results', 'production-exam-4', 'held-out-pages.json'), encoding='utf-8') as f: listed = [p['address'] for p in json.load(f)['sample']]
        self.assertEqual(sorted(self.opened_on_macos('production-exam-4')), sorted(listed))


if __name__ == '__main__': unittest.main()
