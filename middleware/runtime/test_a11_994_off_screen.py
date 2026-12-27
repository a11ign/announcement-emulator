"""A11-994: the Tab stops where Foresay and the boxes disagree on `off screen`. One class a rule, with small hand-made DOMs and trees."""
import unittest

import page_dom
from predictor import off_screen
from predictor import trees as predictor_trees

WINDOW = {'pageX': 0, 'pageY': 0, 'clientWidth': 1000, 'clientHeight': 800}


def clipped_link(link, clipper):
    """A link (node 3) of the box `link` in a box (node 2) of `clipper` that hides what overflows it."""
    dom = page_dom.Dom.__new__(page_dom.Dom)
    dom.by_backend = {1: {'tag': 'body', 'up': None}, 2: {'tag': 'div', 'up': 1, 'bounds': clipper, 'style': {'overflow-x': 'hidden', 'overflow-y': 'hidden'}},
                      3: {'tag': 'a', 'up': 2, 'bounds': link, 'style': {'display': 'block'}, 'children': []}}
    return dom


class WhatTheClippersLeave(unittest.TestCase):
    CORNER = [-1, -1, 1, 1]      # 18145's box

    def off(self, link, clipper, focusable=True): return clipped_link(link, clipper).is_offscreen(3, WINDOW, focusable)

    def test_a_link_that_only_touches_the_window_through_its_clipper_is_off_screen(self):
        self.assertTrue(self.off([-1, -35, 52, 68], self.CORNER))

    def test_a_link_clear_of_a_clipper_that_is_outside_the_window_is_off_screen(self):
        self.assertTrue(self.off([-1, 145, 52, 68], self.CORNER))

    def test_a_link_partly_inside_a_clipper_in_the_window_is_on_screen(self):
        self.assertFalse(self.off([90, 90, 52, 68], [0, 0, 100, 100]))

    def test_a_box_with_both_sides_that_is_cut_off_is_not_one_cut_at_an_edge(self):
        dom = clipped_link([200, 10, 50, 20], [0, 0, 100, 100])
        self.assertEqual((dom.is_offscreen(3, WINDOW, True), dom.cut_at_edge(3, WINDOW)), (True, False))

    def test_a_link_in_a_shut_box_in_the_window_is_off_screen(self):
        self.assertTrue(self.off([90, 90, 52, 68], [100, 100, 200, 0]))

    def test_a_node_the_focus_cannot_reach_is_judged_by_its_own_box(self):
        self.assertFalse(self.off([-1, -35, 52, 68], self.CORNER, focusable=False))


class WhatTheClippersLeaveLeavesAlone(unittest.TestCase):
    def test_a_shut_box_on_the_edge_of_the_window_is_off_screen(self):
        self.assertTrue(clipped_link([10, 0, 50, 20], [0, 0, 1000, 0]).is_offscreen(3, WINDOW, True))

    def test_a_box_that_clips_one_way_only_clips_both_ways(self):
        """Chromium's `kClipsChildren` is one flag for both axes (`ax_object.cc` `HasNonVisibleOverflow`; `ax_tree.cc:1052-1055`)."""
        dom = clipped_link([10, -10, 50, 40], [0, -50, 1000, 50])
        dom.by_backend[2]['style'] = {'overflow-x': 'clip', 'overflow-y': 'visible'}
        self.assertTrue(dom.is_offscreen(3, WINDOW, True))

    def test_the_children_of_a_box_of_no_size_do_not_show_it_through_a_clipper_outside_the_window(self):
        dom = clipped_link([-1, 145, 0, 0], [-1, -1, 1, 1])
        dom.by_backend[3].update(style={'display': 'inline'}, children=[4])
        dom.by_backend[4] = {'tag': 'img', 'up': 3, 'bounds': [-1, 145, 52, 68]}
        link = {'state': {'focusable': True}, 'location': {'left': -1, 'top': 145, 'width': 0, 'height': 0}}
        self.assertFalse(dom.shown_by_children(link, 3, [{'location': {'left': -1, 'top': 145, 'width': 52, 'height': 68}}], WINDOW))


def node(uid=1, off=False, clipped=None, role='link', top=10, **extra):
    state = {'offscreen': True} if off else {}
    return {'uid': uid, 'ix': uid, 'role': role, 'state': state, 'location': {'left': 10, 'top': top, 'width': 100, 'height': 20},
            **({} if clipped is None else {'clippedBy': clipped, 'clippedShut': False}), **extra}


def tree(t, *nodes, ms=10, scroll=0): return {'t': t, 'ms': ms, 'nodes': list(nodes), 'viewport': dict(WINDOW, pageY=scroll)}


def stays(trees, uid=1, **event):
    return off_screen.stays_off_screen(trees, predictor_trees.node_of(trees[0], uid) or predictor_trees.node_of(trees[-1], uid), {'t': 1000, **event})


class SeenBetweenTheTrees(unittest.TestCase):
    """18123: a slide moved in as its link takes the focus, and moved back: clipped in the trees before and after. The tree that has it is stamped 1 ms before the focus, as 18632's."""
    BEFORE, AFTER = tree(800, node(off=True, clipped=9)), tree(1300, node(off=True, clipped=9))

    def test_a_link_shown_in_a_tree_of_the_move_is_on_screen(self):
        self.assertFalse(stays([self.BEFORE, tree(999, node()), self.AFTER]))

    def test_a_tree_that_has_it_on_screen_but_clipped_does_not_show_it(self):
        self.assertTrue(stays([self.BEFORE, tree(999, node(clipped=9)), self.AFTER]))

    def test_a_clipped_tree_still_shows_one_that_no_box_cut_in_both_trees(self):
        before, after = tree(800, node(off=True)), tree(1300, node(off=True))
        self.assertFalse(stays([before, tree(999, node(clipped=9)), after]))

    def test_one_no_tree_shows_stays_off_screen(self):
        self.assertTrue(stays([self.BEFORE, self.AFTER]))


class AFramesDocument(unittest.TestCase):
    """18660: the stop is a frame's document, whose own box is in the frame's coordinates and always on the screen."""
    def trees(self, frame_off):
        return [tree(t, node(2, off=frame_off, role='iframe', childrenIx=[3]), node(3, role='rootWebArea')) for t in (800, 1300)]

    def test_in_a_frame_that_is_off_screen_it_is_off_screen(self):
        self.assertTrue(stays(self.trees(True), uid=3))

    def test_a_frame_that_a_tree_of_the_move_shows_is_on_screen(self):
        before, after = self.trees(True)
        between = tree(999, node(2, role='iframe', childrenIx=[3]), node(3, role='rootWebArea'))
        self.assertFalse(stays([before, between, after], uid=3))

    def test_a_frame_inside_a_frame_is_not_judged_by_its_box(self):
        def read(t): return tree(t, node(4, role='iframe', childrenIx=[5]), node(5, role='rootWebArea', childrenIx=[2]), node(2, off=True, role='iframe', childrenIx=[3]), node(3, role='rootWebArea'))
        self.assertFalse(stays([read(800), read(1300)], uid=3))

    def test_in_a_frame_that_is_on_screen_it_is_on_screen(self):
        self.assertFalse(stays(self.trees(False), uid=3))


class AnElementThatArrivesHidden(unittest.TestCase):
    """18511: a menu item that is in no tree before the move, hidden at its `focusin`, and off screen after."""
    def test_off_in_the_tree_after_it_is_off_screen(self):
        self.assertTrue(stays([tree(800), tree(1300, node(off=True))], shown=False))

    def test_one_a_tree_of_the_move_shows_is_on_screen(self):
        self.assertFalse(stays([tree(800), tree(999, node()), tree(1300, node(off=True))], shown=False))

    def test_one_its_frames_document_scrolls_to_is_on_screen(self):
        def read(t, *inner): return tree(t, node(2, role='iframe', childrenIx=[3]), node(3, role='rootWebArea', childrenIx=[1] if inner else []), *inner)
        self.assertFalse(stays([read(800), read(1300, node(off=True, top=2000))], shown=False))

    def test_on_in_the_tree_after_it_is_on_screen(self):
        self.assertFalse(stays([tree(800), tree(1300, node())], shown=False))


class AScrollThatCannotBringItIn(unittest.TestCase):
    """18539: a button past the right edge of the window, on a page that scrolled up and down only."""
    def trees(self, left_before, left_after, side=0):
        def read(t, left, top, scroll, x):
            moved = node(uid=2, off=scroll > 600)      # off before and on after: the view moved
            beside = node(off=True)
            beside['location'] = {'left': left, 'top': top, 'width': 100, 'height': 20}
            made = tree(t, beside, moved, scroll=scroll)
            made['viewport']['pageX'] = x
            return made
        return [read(800, left_before, 1500, 900, 0), read(2600, left_after, 700, 300, side)]

    def test_right_of_the_window_in_both_trees_it_is_off_screen(self):
        self.assertTrue(stays(self.trees(1100, 1100)))

    def test_one_left_of_the_window_is_left_to_the_scroll(self):
        self.assertFalse(stays(self.trees(-300, -300)))

    def test_one_that_moved_sideways_is_left_to_the_scroll(self):
        self.assertFalse(stays(self.trees(1400, 1100)))

    def test_on_a_window_scrolled_sideways_it_is_left_to_the_scroll(self):
        self.assertFalse(stays(self.trees(1100, 1100, side=50)))


if __name__ == '__main__':
    unittest.main()
