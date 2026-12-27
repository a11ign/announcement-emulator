"""A11-908: the seventh production exam. python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_production_exam_7.py'   (from the repository root)"""
import unittest

import quiet_monitoring  # noqa: F401
import test_production_exam_5 as five


class RegisteredSeven(unittest.TestCase):
    def test_exam_7_freezes_56_pages_at_least_44_taken_in_turn_and_read_at_1920x1009(self):
        code = "import production_exam as pe, inspect; print(pe.MOST, pe.FEWEST_FROZEN, inspect.signature(pe.take_first_passing).parameters['interleave'].default, pe.WINDOW)"
        self.assertEqual(five.in_exam('production-exam-7', code), '56 44 True (1920, 1009)')

    def test_the_workflow_starts_on_exam_7s_stamp_and_its_name_check_lets_it_through(self):
        it = five.Registered()
        self.assertIn('middleware/results/production-exam-7/macos-run.txt', it.workflow()[True]['push']['paths'])
        self.assertEqual(it.run_name_check('production-exam-7'), (0, 'exam=production-exam-7\n'))


if __name__ == '__main__': unittest.main()
