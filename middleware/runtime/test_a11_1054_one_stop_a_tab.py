"""A11-1054: one Tab press is one stop. The fleet asks NVDA+Tab after each Tab, so a stop is where the focus rests: a focus a script passes on within the press, before the fleet can have asked, is none.

No NVDA: the stand-ins of `test_a11_909_silent_tab.py`."""
import unittest

from predictor import keys
from predictor.keys import passed_focus_moves
from test_a11_909_silent_tab import Telling, tree
from test_lost_events import focus, key


def tab(t, doc='one', **extra): return key(t, name='Tab', doc=doc, **extra)
def move(t, uid=3, doc='one', **extra): return focus(t, backendNodeId=uid, doc=doc, **extra)
def framed(t, **extra): return focus(t, backendNodeId=3, **extra)      # a frame's focus move says no document


class OneStopATab(Telling):
    def passed(self, *steps):
        """The times of the focus moves marked as no stop, each with whether the move the focus went on to has the same time."""
        self.run_page(dict(tree(1), doc='one'), *steps, dict(tree(10_000), doc='one'))
        return [(r['stopAt'], r.get('sameMs', False)) for r in self.records if r['kind'] == 'focus-passed']

    def test_a_focus_passed_on_once_leaves_the_last_as_the_stop(self):
        self.assertEqual(self.passed(tab(10), move(11), move(13)), [(11, False)])

    def test_a_focus_passed_on_twice_leaves_the_last_as_the_stop(self):
        self.assertEqual(self.passed(tab(10), move(11), move(12), move(13)), [(11, False), (12, False)])

    def test_each_tab_has_its_own_stop(self):
        self.assertEqual(self.passed(tab(10), move(11), tab(400), move(401), move(402), tab(800), move(801)), [(401, False)])

    def test_a_focus_passed_on_before_the_fleet_can_have_asked_is_no_stop(self):
        self.assertEqual(self.passed(tab(10), move(11), move(10 + keys.ASKED_AFTER_MS)), [(11, False)])

    def test_a_focus_passed_on_later_is_a_stop_of_its_own(self):
        self.assertEqual(self.passed(tab(10), move(11), move(10 + keys.ASKED_AFTER_MS + 1)), [])

    def test_the_limit_is_the_walks_hundred_milliseconds_after_the_tab(self):
        self.assertEqual(self.passed(tab(10), move(11), move(110)), [(11, False)])

    def test_the_time_is_counted_from_the_tab_and_not_from_the_move_before(self):
        self.assertEqual(self.passed(tab(10), move(11), move(60), move(150)), [(11, False)])

    def test_the_focus_before_the_first_tab_is_left_as_it_is(self):
        self.assertEqual(self.passed(move(2), move(5), tab(10), move(11)), [])

    def test_a_move_after_another_key_is_not_the_tabs(self):
        self.assertEqual(self.passed(tab(10), move(11), key(12, name='Escape', doc='one'), move(13)), [])

    def test_shift_tab_is_a_press_too(self):
        self.assertEqual(self.passed(key(9, name='Shift', doc='one'), tab(10, shift=True), move(11), move(13)), [(11, False)])

    def test_a_tab_with_a_modifier_is_no_press(self):
        self.assertEqual(self.passed(tab(10, ctrl=True), move(11), move(13)), [])

    def test_a_modifier_pressed_after_the_tab_does_not_end_the_press(self):
        self.assertEqual(self.passed(tab(10), move(11), key(12, name='Shift', doc='one'), move(13)), [(11, False)])

    def test_a_focus_passed_on_in_the_same_millisecond_says_so(self):
        self.assertEqual(self.passed(tab(10), move(11), move(11, uid=1)), [(11, True)])

    def test_a_frames_move_dated_before_its_key_does_not_take_the_stop_away(self):
        self.assertEqual(self.passed(tab(10), move(11), framed(13), tab(16)), [])

    def test_keys_and_moves_inside_a_frame_are_left_as_they_are(self):
        self.assertEqual(self.passed(key(10, name='Tab'), framed(11), framed(13)), [])

    def test_a_focus_in_the_next_document_does_not_take_the_stop_away(self):
        self.assertEqual(self.passed(tab(10), move(11), move(13, doc='two')), [])

    def test_two_pages_keep_their_own_presses(self):
        self.assertEqual(self.passed(tab(10), move(11), move(13, url='http://y/', page=2)), [])

    def test_outside_agreement_mode_nothing_is_marked(self):
        self.predictor.report_focus = False
        self.assertEqual(self.passed(tab(10), move(11), move(13)), [])


class AnyOrderOfArrival(unittest.TestCase):
    def marked(self, *heard):
        found, before = [], []
        for event in heard:
            before.append(event)
            if event['e'] == 'focusin': found += [passed['t'] for passed, _ in passed_focus_moves(before, event)]
        return sorted(found)

    def test_a_move_heard_after_the_one_it_passed_the_focus_to_is_the_one_marked(self):
        self.assertEqual(self.marked(tab(10), move(13), move(11)), [11])
        self.assertEqual(self.marked(tab(10), move(13), move(11), move(12)), [11, 12])

    def test_the_next_key_ends_the_press_whenever_its_move_is_heard(self):
        self.assertEqual(self.marked(tab(10), key(12, name='Escape', doc='one'), move(13), move(11)), [])


if __name__ == '__main__': unittest.main()
