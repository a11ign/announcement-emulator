"""A11-791 step 3, P4a: a field that a shut box clips, clicked as the test's last act (no tree is read after the move), is `off screen` as the fleet says (18117 on both builds, 18145 on 159)."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from predictor import off_screen
from test_round3_tab_stops import button, tree_of

MOVE = {'t': 10, 'backendNodeId': 1}


def told(*trees, uid=None):
    node = trees[0]['nodes'][1]
    return off_screen.stays_off_screen(list(trees), node if uid is None else dict(node, uid=uid), MOVE)


class AClickWithNoTreeAfterIt(unittest.TestCase):
    def test_a_node_a_shut_box_clips_in_the_tree_in_force_is_off_the_screen(self):
        self.assertTrue(told(tree_of(button(1, 'Email', clippedBy=7, clippedShut=True), t=1)))

    def test_a_node_a_box_with_room_clips_is_taken_as_on_the_screen_as_before(self):
        """The box may have shown it and scrolled on: that needs the tree after the move."""
        self.assertFalse(told(tree_of(button(1, 'Email', clippedBy=7, clippedShut=False), t=1)))
        self.assertFalse(told(tree_of(button(1, 'Email', clippedBy=7), t=1)))

    def test_a_node_off_the_screen_that_no_box_clips_is_taken_as_on_the_screen_as_before(self):
        self.assertFalse(told(tree_of(button(1, 'Email', state={'offscreen': True}), t=1)))

    def test_a_node_in_view_is_not_off_it(self):
        self.assertFalse(told(tree_of(button(1, 'Email'), t=1)))

    def test_a_node_the_tree_does_not_have_is_taken_as_on_the_screen(self):
        self.assertFalse(told(tree_of(button(1, 'Email', clippedBy=7, clippedShut=True), t=1), uid=99))

    def test_no_tree_in_force_is_taken_as_on_the_screen(self):
        """The only tree was read after the move."""
        self.assertFalse(told(tree_of(button(1, 'Email', clippedBy=7, clippedShut=True), t=200)))

    def test_a_tree_after_the_move_still_decides(self):
        """With one, the rule is the two trees': a shut box that the second tree no longer has clipping the node does not hold it off the screen."""
        self.assertFalse(told(tree_of(button(1, 'Email', clippedBy=7, clippedShut=True), t=1), tree_of(button(1, 'Email'), t=200)))
        self.assertTrue(told(tree_of(button(1, 'Email', clippedBy=7, clippedShut=True), t=1), tree_of(button(1, 'Email', clippedBy=7, clippedShut=True), t=200)))

    def test_a_move_the_browser_named_no_element_for_is_told_the_same(self):
        """A recording of the extension has no DOM node on its events and answers at once, so it has no tree after the move more often."""
        tree = tree_of(button(1, 'Email', clippedBy=7, clippedShut=True), t=1)
        self.assertTrue(off_screen.stays_off_screen([tree], tree['nodes'][1], {'t': 10}))

    def test_the_geometry_row_says_so_with_no_tree_after(self):
        tree = tree_of(button(1, 'Email', clippedBy=7, clippedShut=True), t=1)
        row = off_screen.focus_geometry([tree], tree['nodes'][1], MOVE, True)
        self.assertIsNone(row['after'])
        self.assertTrue(row['staysOffScreen'])


if __name__ == '__main__': unittest.main()
