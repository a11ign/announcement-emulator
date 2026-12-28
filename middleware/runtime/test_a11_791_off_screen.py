"""A11-791 step 3, P4a: a move with no tree after it and no reading of the page's is answered by the one tree there is."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from predictor import off_screen
from test_round3_tab_stops import button, tree_of

MOVE = {'t': 10, 'backendNodeId': 1}


def told(*trees, uid=None):
    node = trees[0]['nodes'][1]
    return off_screen.off_screen_at_stop(list(trees), node if uid is None else dict(node, uid=uid), MOVE)


class AClickWithNoTreeAfterIt(unittest.TestCase):
    def test_a_node_a_box_with_room_clips_is_taken_as_on_the_screen_as_before(self):
        """A tree says whether it is off the screen; that a box clips it is the reading's to say."""
        self.assertFalse(told(tree_of(button(1, 'Email', clippedBy=7, clippedShut=False), t=1)))
        self.assertFalse(told(tree_of(button(1, 'Email', clippedBy=7), t=1)))

    def test_a_node_in_view_is_not_off_it(self):
        self.assertFalse(told(tree_of(button(1, 'Email'), t=1)))

    def test_a_node_the_tree_does_not_have_is_taken_as_on_the_screen(self):
        self.assertFalse(told(tree_of(button(1, 'Email', clippedBy=7, clippedShut=True), t=1), uid=99))

    def test_no_tree_in_force_is_taken_as_on_the_screen(self):
        self.assertFalse(told(tree_of(button(1, 'Email', clippedBy=7, clippedShut=True), t=200)))

    def test_the_geometry_row_says_so_with_no_tree_after(self):
        tree = tree_of(button(1, 'Email', clippedBy=7, clippedShut=True), t=1)
        row = off_screen.focus_geometry([tree], tree['nodes'][1], MOVE, True)
        self.assertIsNone(row['after'])
        self.assertTrue(row['staysOffScreen'])


if __name__ == '__main__': unittest.main()
