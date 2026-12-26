"""A11-994: the Tab stops where Foresay and the boxes disagree on `off screen`. One class a rule, with small hand-made DOMs and trees."""
import unittest

import axtree, predict

WINDOW = {'pageX': 0, 'pageY': 0, 'clientWidth': 1000, 'clientHeight': 800}


def clipped_link(link, clipper):
    """A link (node 3) of the box `link` in a box (node 2) of `clipper` that hides what overflows it."""
    dom = axtree.Dom.__new__(axtree.Dom)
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

    def test_a_link_in_a_shut_box_in_the_window_is_left_to_the_clipped_rules(self):
        self.assertFalse(self.off([90, 90, 52, 68], [100, 100, 200, 0]))

    def test_a_node_the_focus_cannot_reach_is_judged_by_its_own_box(self):
        self.assertFalse(self.off([-1, -35, 52, 68], self.CORNER, focusable=False))


def node(uid=1, off=False, clipped=None, role='link', top=10, **extra):
    state = {'offscreen': True} if off else {}
    return {'uid': uid, 'ix': uid, 'role': role, 'state': state, 'location': {'left': 10, 'top': top, 'width': 100, 'height': 20},
            **({} if clipped is None else {'clippedBy': clipped, 'clippedShut': False}), **extra}


def tree(t, *nodes, ms=10, scroll=0): return {'t': t, 'ms': ms, 'nodes': list(nodes), 'viewport': dict(WINDOW, pageY=scroll)}


def stays(trees, uid=1, **event):
    return predict.stays_off_screen(trees, predict.node_of(trees[0], uid) or predict.node_of(trees[-1], uid), {'t': 1000, **event})


class SeenBetweenTheTrees(unittest.TestCase):
    """18123: a slide moved in as its link takes the focus, and moved back: clipped in the trees before and after. The tree that has it is stamped 1 ms before the focus, as 18632's."""
    BEFORE, AFTER = tree(800, node(off=True, clipped=9)), tree(1300, node(off=True, clipped=9))

    def test_a_link_shown_in_a_tree_of_the_move_is_on_screen(self):
        self.assertFalse(stays([self.BEFORE, tree(999, node()), self.AFTER]))

    def test_a_tree_that_has_it_on_screen_but_clipped_does_not_show_it(self):
        self.assertTrue(stays([self.BEFORE, tree(999, node(clipped=9)), self.AFTER]))

    def test_one_no_tree_shows_stays_off_screen(self):
        self.assertTrue(stays([self.BEFORE, self.AFTER]))


class AFramesDocument(unittest.TestCase):
    """18660: the stop is a frame's document, whose own box is in the frame's coordinates and always on the screen."""
    def trees(self, frame_off):
        return [tree(t, node(2, off=frame_off, role='iframe', childrenIx=[3]), node(3, role='rootWebArea')) for t in (800, 1300)]

    def test_in_a_frame_that_is_off_screen_it_is_off_screen(self):
        self.assertTrue(stays(self.trees(True), uid=3))

    def test_in_a_frame_that_is_on_screen_it_is_on_screen(self):
        self.assertFalse(stays(self.trees(False), uid=3))


class AnElementThatArrivesHidden(unittest.TestCase):
    """18511: a menu item that is in no tree before the move, hidden at its `focusin`, and off screen after."""
    def test_off_in_the_tree_after_it_is_off_screen(self):
        self.assertTrue(stays([tree(800), tree(1300, node(off=True))], shown=False))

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
