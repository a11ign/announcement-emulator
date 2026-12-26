"""A11-889: what Foresay said of a page moved with when its trees were read against the keys the test pressed. Three places took a tree for something its read time does not allow: `off screen` (18689), the tree a
load is swept from (18702's lists) and the tree a focus move is told from (18702's links). No NVDA: the predictor runs on the stand-ins of `test_node_loss.py`."""
import os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from predictor import names, off_screen
from predictor import keys as predictor_keys
from predictor import trees as predictor_trees
from test_lost_events import Predicting, focus, key, page_tree
from test_node_loss import node
from test_round3_tab_stops import button, tree_of

MOVE = {'t': 100, 'backendNodeId': 1}
WHERE_IT_WAS, SCROLLED_TO_IT = 483, 895


def read(t, scrolled_to, offscreen):
    link = button(1, 'Frank', location={'left': 640, 'top': 1534, 'width': 91, 'height': 14}, state={'offscreen': offscreen})
    return dict(tree_of(link, t=t), viewport={'pageX': 0, 'pageY': scrolled_to})


def stays(*trees): return off_screen.stays_off_screen(list(trees), trees[0]['nodes'][1], MOVE)


class OffScreenAfterTheKeysHaveScrolledOn(unittest.TestCase):
    before = read(1, WHERE_IT_WAS, True)
    back = (read(1000, WHERE_IT_WAS, True), read(1300, WHERE_IT_WAS, True))      # the next Tabs have scrolled the page back

    def test_a_node_a_tree_showed_on_screen_before_the_page_scrolled_back_was_reached(self):
        self.assertFalse(stays(self.before, read(500, SCROLLED_TO_IT, False), *self.back))

    def test_a_tree_read_at_once_shows_it_too(self):
        self.assertFalse(stays(self.before, read(110, SCROLLED_TO_IT, False), *self.back))

    def test_a_node_no_tree_shows_on_screen_stays_off_it(self):
        self.assertTrue(stays(self.before, *self.back))
        self.assertTrue(stays(self.before, read(500, SCROLLED_TO_IT, True), *self.back))

    def test_the_tree_being_read_as_the_focus_moved_shows_it_too(self):
        self.assertFalse(stays(self.before, dict(read(90, SCROLLED_TO_IT, False), ms=200), *self.back))

    def test_a_tree_from_before_the_move_says_nothing_of_it(self):
        self.assertTrue(stays(read(0, SCROLLED_TO_IT, False), self.before, *self.back))


def tree_at(t, *extra, **fields):
    """A tree of the page with a link and `extra` nodes beside it."""
    snap = page_tree(t)
    link = node(1, 'link', 'Law', backendId=1)
    nodes = [dict(snap['nodes'][0], childrenIx=[1, *(n['ix'] for n in extra)]), link, *extra]
    return predictor_trees.index_children(dict(snap, nodes=nodes, **fields))


MENU = node(2, 'list', 'Products', backendId=2)
LATE = node(3, 'list', 'Return Policy', backendId=3)      # drawn by the page itself, and not where the focus is


class AMenuBesideTheButtonThatOpenedIt(unittest.TestCase):
    def shown(self, *kids):
        """A tree of a root, a container, the button in it (focused) and `kids` beside the button."""
        snap = page_tree(1)
        holder = node(1, 'genericContainer', '', backendId=1, childrenIx=[2, *(k['ix'] for k in kids)])
        nodes = [dict(snap['nodes'][0], childrenIx=[1]), holder, node(2, 'popUpButton', 'Products', backendId=2), *kids]
        return predictor_trees.index_children(dict(snap, nodes=nodes, focusIx=2))

    def test_what_is_new_beside_the_focus_was_opened_there(self):
        self.assertTrue(predictor_keys.opened_at_the_focus(self.shown(node(3, 'list', 'Menu', backendId=3)), self.shown()))

    def test_a_tree_with_nothing_new_has_opened_nothing(self):
        self.assertFalse(predictor_keys.opened_at_the_focus(self.shown(), self.shown()))


class TheTreeALoadIsSweptFrom(Predicting):
    def setUp(self):
        super().setUp()
        self.swept = []
        self.predictor.schedule_sweep = lambda page, snap, *a, **k: self.swept.append(snap['t'])
        self.predictor.on_snapshot(tree_at(1))

    def swept_after(self, *keys, why=('keydown',), read_since_the_load=True, drawn=MENU, focus_ix=2):
        if read_since_the_load: self.predictor.on_snapshot(tree_at(50))
        self.hear(*(key(t, name=name, page=1) for t, name in keys))
        self.predictor.on_snapshot(tree_at(500, dict(drawn, ix=2), why=list(why), focusIx=focus_ix))
        self.predictor.finish()
        return self.swept

    def test_a_read_that_began_after_the_second_key_is_not_the_page_as_it_loaded(self):
        self.assertEqual(self.swept_after((100, 'Tab'), (400, 'Tab')), [50])

    def test_a_late_drawing_page_whose_focus_is_elsewhere_is(self):
        self.assertEqual(self.swept_after((100, 'Tab'), (400, 'Tab'), drawn=LATE, focus_ix=1), [500])

    def test_a_read_that_is_also_the_load_is(self):
        self.assertEqual(self.swept_after((100, 'Tab'), (400, 'Tab'), why=('keydown', 'loadComplete')), [500])

    def test_the_only_read_since_the_load_is(self):
        self.assertEqual(self.swept_after((100, 'Tab'), (400, 'Tab'), read_since_the_load=False), [500])

    def test_the_read_of_the_first_key_is(self):
        self.assertEqual(self.swept_after((100, 'Tab')), [500])

    def test_a_modifier_is_no_key_of_its_own(self):
        self.assertEqual(self.swept_after((100, 'Shift'), (101, 'Tab')), [500])

    def test_a_key_after_the_read_began_does_not_count(self):
        self.assertEqual(self.swept_after((100, 'Tab'), (600, 'Tab')), [500])


class AFocusMoveWhileATreeWasBeingRead(Predicting):
    def setUp(self):
        super().setUp()
        self.told = []
        self.predictor.move_focus = lambda page, snap, node, t, **k: self.told.append(snap['t']) or {}
        self.predictor.on_snapshot(tree_at(1))

    def told_from(self, move_at, read_ms, focus_ix):
        self.hear(focus(move_at, page=1, backendNodeId=1))
        self.predictor.on_snapshot(tree_at(100, ms=read_ms, focusIx=focus_ix))
        return self.told

    def test_the_tree_that_shows_the_element_focused_tells_it(self):
        self.assertEqual(self.told_from(101, 200, focus_ix=1), [100])

    def test_a_move_of_a_page_with_no_tree_waits(self):
        self.hear(focus(101, page=2, url='http://y/', backendNodeId=1))
        self.predictor.on_snapshot(tree_at(100, ms=200, focusIx=1))
        self.assertEqual(self.told, [])

    def test_it_is_not_told_before_a_key_that_still_waits(self):
        self.predictor.on_key = lambda page, event: None
        self.hear(key(101, page=1))
        self.assertEqual(self.told_from(105, 200, focus_ix=1), [])

    def test_the_characters_the_element_showed_are_kept_over_a_read_that_began_first(self):
        snap, moved = tree_at(100, focusIx=1), {'t': 101, 'drawn': 'x'}
        self.assertEqual(names.drawn_on_focus(snap, snap['nodes'][1], moved), 'x')
        self.assertEqual(names.drawn_on_focus(snap, snap['nodes'][1], dict(moved, t=99)), '')

    def test_a_tree_whose_read_had_ended_waits_for_the_next(self):
        self.assertEqual(self.told_from(400, 200, focus_ix=1), [])

    def test_a_tree_with_the_focus_elsewhere_waits_for_the_next(self):
        self.assertEqual(self.told_from(101, 200, focus_ix=0), [])


if __name__ == '__main__': unittest.main()
