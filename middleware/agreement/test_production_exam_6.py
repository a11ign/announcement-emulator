"""A11-824: the sixth production exam. python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_production_exam_6.py'   (from the repository root)"""
import os, unittest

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


if __name__ == '__main__': unittest.main()
