"""A11-781 step 3: a page that did not scroll cannot have brought a node on screen (18117's `off screen`)."""
import os, sys, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from predictor import off_screen
from test_round3_tab_stops import button, tree_of

VIEW = {'pageX': 0, 'pageY': 0, 'clientWidth': 1920, 'clientHeight': 1080}
OFF = {'offscreen': True}
BOX = {'top': -42, 'left': 10, 'width': 100, 'height': 20}


def trees(*, scroll=(0, 0), box=(BOX, BOX), viewports=True, beside=(True, False)):
    """Two trees of a link that is off the screen in both, and a button beside it that changes side between them (a header that collapsed); `scroll` is where the page is in the second tree."""
    out = []
    for t, (side, place, where) in ((1, (beside[0], box[0], (0, 0))), (200, (beside[1], box[1], scroll))):
        snap = tree_of(button(1, 'Subscribe', state=dict(OFF), location=dict(place)), button(2, 'Beside', state=dict(OFF) if side else {}), t=t)
        if viewports: snap['viewport'] = dict(VIEW, pageX=where[0], pageY=where[1])
        out.append(snap)
    return out


def told(pair): return off_screen.stays_off_screen(pair, pair[0]['nodes'][1], {'t': 10, 'backendNodeId': 1})


class AStillPage(unittest.TestCase):
    def test_a_node_stays_off_the_screen_when_the_page_did_not_scroll_and_another_node_left_the_view(self):
        self.assertTrue(told(trees(beside=(False, True))))

    def test_another_node_that_came_into_view_on_a_page_that_did_not_scroll_is_the_page_drawing_something(self):
        """18160's skip links: the fleet says nothing, so the rule does not claim them."""
        self.assertFalse(told(trees(beside=(True, False))))

    def test_a_page_that_scrolled_says_nothing_of_the_node(self):
        self.assertFalse(told(trees(scroll=(0, 300))))
        self.assertFalse(told(trees(scroll=(40, 0))))

    def test_a_box_that_moved_is_not_one_the_page_held_still(self):
        self.assertFalse(told(trees(box=(BOX, dict(BOX, top=30)))))

    def test_trees_with_no_viewport_are_not_the_same_view(self):
        self.assertFalse(told(trees(viewports=False)))

    def test_one_tree_with_no_viewport_is_not_the_same_view(self):
        pair = trees()
        del pair[1]['viewport']
        self.assertFalse(told(pair))

    def test_a_node_with_no_box_is_not_held_still(self):
        pair = trees()
        for snap in pair: del snap['nodes'][1]['location']
        self.assertFalse(told(pair))

    def test_nothing_else_moving_still_stays_off_screen_as_before(self):
        self.assertTrue(told(trees(beside=(True, True), viewports=False)))

    def test_a_node_on_the_screen_after_it_is_on_it(self):
        pair = trees()
        pair[1]['nodes'][1]['state'] = {}
        self.assertFalse(told(pair))


if __name__ == '__main__': unittest.main()
