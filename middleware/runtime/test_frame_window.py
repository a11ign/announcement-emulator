"""python3 -m unittest test_frame_window   (from middleware/runtime)

A frame's document that takes the focus is judged by the window as the stop before left it. The browser scrolls to nothing as it gives a frame the focus, and the tree in force can be older than the scroll before."""
import unittest

import quiet_monitoring  # noqa: F401
from predictor import off_screen

SIZE = {'pageX': 0, 'clientWidth': 1000, 'clientHeight': 800}


def tree(t, top, scrolled=0, off=False, **frame):
    return {'t': t, 'ms': 10, 'viewport': {**SIZE, 'pageY': scrolled}, 'nodes': [
        {'uid': 0, 'ix': 0, 'role': 'rootWebArea', 'state': {}, 'childrenIx': [1]},
        {'uid': 1, 'ix': 1, 'role': 'iframe', 'state': {'offscreen': True} if off else {}, 'childrenIx': [2], 'location': {'left': 10, 'top': top, 'width': 300, 'height': 200}, **frame},
        {'uid': 2, 'ix': 2, 'role': 'rootWebArea', 'state': {}, 'childrenIx': []}]}


def reading(t, scrolled, **more): return {'t': t, 'viewport': {**SIZE, 'pageY': scrolled}, **more}


def off(snap, window=None): return off_screen.off_screen_at_stop([snap], {'uid': 2}, {'t': 1000}, window)


class TheWindowAFrameIsJudgedBy(unittest.TestCase):
    def test_a_tree_older_than_the_scroll_to_the_stop_before_does_not_call_it_off(self):
        old = tree(500, top=1200, off=True)
        self.assertTrue(off(old))
        self.assertFalse(off(old, reading(900, 600)))

    def test_a_frame_the_scroll_before_left_behind_is_off(self):
        old = tree(500, top=100)
        self.assertFalse(off(old))
        self.assertTrue(off(old, reading(900, 600)))

    def test_a_reading_older_than_the_tree_says_nothing(self):
        self.assertFalse(off(tree(500, top=1200, scrolled=600), reading(400, 0)))

    def test_a_frame_cut_off_inside_the_trees_window_stays_off(self):
        self.assertTrue(off(tree(500, top=700, off=True), reading(900, 600)))

    def test_a_frame_fixed_to_the_window_is_not_moved_by_the_scroll(self):
        self.assertTrue(off(tree(500, top=500), reading(900, 5000)))
        self.assertFalse(off(tree(500, top=500, pinned=True), reading(900, 5000)))


class TheReadingThatSaysWhereTheWindowStands(unittest.TestCase):
    def test_one_made_in_a_frame_of_another_site_does_not(self):
        self.assertIsNone(off_screen.window_read({'reading': reading(1, 0, frame='other')}))
        self.assertIsNone(off_screen.window_read({}))
        self.assertIsNone(off_screen.window_read(None))
        mine = reading(1, 0, frame=None)
        self.assertIs(off_screen.window_read({'reading': mine}), mine)


if __name__ == '__main__':
    unittest.main()
