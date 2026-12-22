"""A11-824: the sixth production exam. python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_production_exam_6.py'   (from the repository root)"""
import glob, json, os, subprocess, tempfile, unittest

import test_production_exam_5 as five


class RegisteredSix(unittest.TestCase):
    def test_exam_6_freezes_56_pages_at_least_44_taken_in_turn_and_read_at_1920x1009(self):
        code = "import production_exam as pe, inspect; print(pe.MOST, pe.FEWEST_FROZEN, inspect.signature(pe.take_first_passing).parameters['interleave'].default, pe.WINDOW)"
        self.assertEqual(five.in_exam('production-exam-6', code), '56 44 True (1920, 1009)')

    def test_the_workflow_starts_on_exam_6s_stamp_and_its_name_check_lets_it_through(self):
        it = five.Registered()
        self.assertIn('middleware/results/production-exam-6/macos-run.txt', it.workflow()[True]['push']['paths'])
        self.assertEqual(it.run_name_check('production-exam-6'), (0, 'exam=production-exam-6\n'))

    def test_the_macos_reading_names_the_committed_step_plans_when_the_exam_has_them(self):
        run = next(s['run'] for s in five.Registered().workflow()['jobs']['reading']['steps'] if 'shard_pages.py' in s.get('run', ''))
        self.assertIn('plans="$GITHUB_WORKSPACE/middleware/results/${EXAM}/sweep-plans.json"', run)
        self.assertIn('if [ -f "$plans" ]; then export AE_SWEEP_PLANS="$plans"; fi', run)
        self.assertLess(run.index('export AE_SWEEP_PLANS'), run.index('npx playwright test'))

    def opened_on_macos(self, exam):
        """The addresses the reading step deals into its shards: its own lines up to the dealing, run from the repository root."""
        run = next(s['run'] for s in five.Registered().workflow()['jobs']['reading']['steps'] if 'shard_pages.py' in s.get('run', ''))
        dealing = run[:run.index('export ANNOUNCEMENT_EMULATOR_TREE')]
        with tempfile.TemporaryDirectory() as d:
            done = subprocess.run(['sh', '-ec', dealing], capture_output=True, text=True, cwd=os.path.join(os.path.dirname(__file__), '..', '..'), env={'PATH': os.environ['PATH'], 'EXAM': exam, 'SHARDS': '4', 'RUNNER_TEMP': d})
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
