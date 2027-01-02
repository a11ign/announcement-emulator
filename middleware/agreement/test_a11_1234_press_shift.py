"""A11-1234: a walk that starts a stop before the box's has its presses set beside the box's by the box's numbers (step_ages.py), which the walk found by where its presses landed (moments.ts `Pace.landed`).
Pure; the walk's side is held by sample-suite/tests/fixtures/a11-1234-asked.spec.ts."""
import unittest

import step_ages

BOX = {'tabs': [1000, 2000, 3000]}


def tab(press, age, **more): return {'step': 'tab', 'press': press, 'age': age, **more}


class OneStopEarly(unittest.TestCase):
    EARLY = [tab(0, 1000, box=-1), tab(1, 2000, box=0), tab(2, 2300, box=1), tab(3, 4500, box=2)]

    def test_the_first_tab_is_the_press_that_matched(self):
        self.assertEqual(step_ages.age_at(self.EARLY, 'first Tab', 0), 2000)

    def test_a_later_press_is_the_box_s(self):
        self.assertEqual(step_ages.age_at(self.EARLY, 'later Tabs', 2), 4500)

    def test_the_worst_press_is_by_the_box_s_numbers(self):
        self.assertEqual(step_ages.worst_press(self.EARLY, BOX), 2)

    def test_a_walk_with_no_number_of_the_box_s_keeps_its_own(self):
        kept = [tab(0, 1000), tab(1, 2000), tab(2, 4500)]
        self.assertEqual((step_ages.age_at(kept, 'first Tab', 0), step_ages.worst_press(kept, BOX)), (1000, 2))


if __name__ == '__main__': unittest.main()
