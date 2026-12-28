"""A11-1079: a tree is of the page before the key only if its read had ended by the key. A tree is dated by the start of its read, and on 18514 a read that began some 10 ms before the first Tab, and took 150 ms, showed the
page as the Tab had scrolled it: it was swept as the page at rest, and its lists replaced the load's. The trees are the tests' own."""
import os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from predictor import modals
from predictor.page import KEPT_TREES
from predictor.predictor import Predictor
from test_empty_load_sweep import root, snapshot
from test_node_loss import StandInNvda, node

QUIET = 2e12      # a clock past every tree's quiet
KEY = 5000


def slide(t, n, read=0, url='http://x/', **over):
    """The page while it shows slide `n`, in a tree whose read began at `t` and took `read` ms."""
    return dict(snapshot([root([1, 2], url), node(1, 'heading', f'Slide {n}'), node(2, 'link', 'More')], t, url), ms=read, **over)


def keyed(t, n, read=0): return slide(t, n, read, why=['keydown'])


def scrolled(t, n, y, read=0):
    """The same, scrolled `y` down the page."""
    return slide(t, n, read, viewport={'pageY': y})


def key_report(t): return {'e': 'keydown', 't': t, 'page': 1, 'url': 'http://x/', 'pageUrl': 'http://x/', 'key': 'Tab', 'code': 'Tab', 'ctrl': False, 'alt': False, 'meta': False, 'shift': False}


def modal(t):
    """A modal notice that opened over the page: the dialog is all the tree has."""
    return snapshot([root([1]), node(1, 'dialog', 'Cookies')], t)


LATE_NOTICE = 1000 + modals.NOTICE_BEFORE_THE_READ_MS + 1      # after the fleet reads: it takes no page's place


class AReadOverTheKey(StandInNvda):
    def setUp(self):
        super().setUp()
        self.records = []
        self.predictor = Predictor(self.records.append)

    def see(self, *trees):
        for tree in trees: self.predictor.on_snapshot(tree)

    def quiet_on(self, *trees):
        for tree in trees:
            self.see(tree)
            self.predictor.settle_states(QUIET)

    def press(self, t=KEY): self.predictor.on_page_event(key_report(t))

    def loads(self):
        self.predictor.finish()
        return [r['lists']['headings'][0] for r in self.records if r['kind'] == 'sweep' and r['trigger'] == 'load']

    def test_a_tree_read_over_the_key_is_not_the_page_at_rest(self):
        self.quiet_on(slide(1000, 1))
        self.see(slide(KEY - 10, 2, read=150))
        self.press()
        self.see(keyed(KEY + 200, 2))
        self.assertEqual(self.loads(), ['Slide 1'])

    def test_a_late_state_opened_after_the_key_is_dropped_when_the_key_arrives(self):
        self.quiet_on(slide(1000, 1))
        self.see(slide(KEY + 50, 2))
        self.press()
        self.see(keyed(KEY + 200, 2))
        self.assertEqual(self.loads(), ['Slide 1'])

    def test_a_key_told_after_its_own_tree_leaves_the_page_before_it_last(self):
        self.quiet_on(slide(1000, 1))
        self.see(slide(KEY + 50, 2), keyed(KEY + 60, 2))
        self.press()
        self.assertEqual(self.loads()[-1], 'Slide 1')

    def test_so_does_one_whose_tree_read_over_the_key_was_swept_at_its_quiet(self):
        self.quiet_on(slide(1000, 1), slide(KEY - 10, 2, read=150))
        self.press()
        self.assertEqual(self.loads()[-1], 'Slide 1')

    def test_a_change_read_before_the_key_is_still_swept_late(self):
        self.quiet_on(slide(1000, 1))
        self.see(slide(KEY - 500, 2, read=100))
        self.press()
        self.assertEqual(self.loads(), ['Slide 1', 'Slide 2'])

    def test_it_is_when_a_read_that_spans_the_key_follows_it(self):
        self.quiet_on(slide(1000, 1))
        self.see(slide(KEY - 500, 2, read=100), slide(KEY - 10, 3, read=150))
        self.press()
        self.assertEqual(self.loads(), ['Slide 1', 'Slide 2'])

    def test_a_read_that_ends_at_the_key_is_before_it(self):
        self.quiet_on(slide(1000, 1))
        self.see(slide(KEY - 100, 2, read=100))
        self.press()
        self.assertEqual(self.loads(), ['Slide 1', 'Slide 2'])

    def test_a_change_from_before_the_key_outlives_a_late_notice_and_a_read_over_the_key(self):
        key_at = LATE_NOTICE + 8000      # the change is older than the trees a page keeps for its focus moves
        self.quiet_on(slide(1000, 1))
        self.see(slide(LATE_NOTICE - 500, 2), modal(LATE_NOTICE), slide(key_at + 30, 3))
        self.press(key_at)
        self.assertEqual(self.loads(), ['Slide 1', 'Slide 2'])

    def test_a_late_state_with_nothing_from_before_the_key_is_dropped_behind_a_late_notice(self):
        self.quiet_on(slide(1000, 1))
        self.see(modal(LATE_NOTICE), slide(LATE_NOTICE + 530, 3))
        self.press(LATE_NOTICE + 500)
        self.assertEqual(self.loads(), ['Slide 1'])

    def test_the_trees_kept_for_the_key_are_no_more_than_a_page_s(self):
        self.quiet_on(slide(1000, 1))
        self.see(*[slide(2000 + n, 1) for n in range(3 * KEPT_TREES)])
        self.assertEqual(len(self.predictor.pages[1].quiet.rested), KEPT_TREES)

    def test_so_are_those_of_a_late_state(self):
        self.quiet_on(slide(1000, 1))
        self.see(*[slide(2000 + n, 2) for n in range(3 * KEPT_TREES)])
        self.assertEqual(len(self.predictor.pages[1].state['kept']), KEPT_TREES)

    def test_with_no_tree_left_from_before_the_key_none_is_taken_for_the_page_at_rest(self):
        self.quiet_on(slide(1000, 1))
        self.see(*[slide(KEY + n, 2) for n in range(KEPT_TREES + 4)])      # more than are kept
        self.press()
        self.assertEqual(self.loads(), ['Slide 1'])

    def test_a_tree_read_for_a_key_is_not_the_page_at_rest_though_it_ended_by_this_key(self):
        self.quiet_on(slide(1000, 1))
        self.see(keyed(KEY - 100, 2, read=100))
        self.press()
        self.assertEqual(self.loads()[-1], 'Slide 1')

    def test_the_key_of_a_tree_that_was_being_read_as_it_was_pressed_is_its_own(self):
        self.quiet_on(slide(1000, 1))
        self.see(slide(KEY - 20, 2, read=50), keyed(KEY - 5, 2, read=100))
        self.press()
        self.assertEqual(self.loads()[-1], 'Slide 1')

    def test_a_late_state_that_goes_back_keeps_nothing_of_the_tree_read_over_the_key(self):
        self.quiet_on(slide(1000, 1))
        self.see(slide(LATE_NOTICE - 500, 2), modal(LATE_NOTICE), slide(LATE_NOTICE + 530, 3))
        self.press(LATE_NOTICE + 500)
        state = self.predictor.pages[1].state
        self.assertEqual({part: state[part]['t'] for part in ('snap', 'fullest', 'last')}, dict.fromkeys(('snap', 'fullest', 'last'), LATE_NOTICE - 500))

    def test_a_late_state_read_before_the_key_is_left_as_it_is(self):
        self.quiet_on(slide(1000, 1))
        fuller = slide(2000, 2)
        fuller['nodes'].append(node(3, 'link', 'Once'))
        fuller['nodes'][0]['childrenIx'].append(3)
        self.see(fuller, slide(2100, 1))
        self.press()
        self.assertEqual(self.predictor.pages[1].state['fullest']['t'], 2000)

    def test_a_late_state_is_not_dropped_by_a_later_key(self):
        self.quiet_on(slide(1000, 1))
        self.see(slide(2000, 2), slide(2100, 1))      # a late state that changed back: the first key has nothing to sweep, and leaves it open
        self.press(2200)
        self.see(slide(3000, 2))
        self.press(2900)
        self.assertEqual(self.loads(), ['Slide 1', 'Slide 2'])

    def test_a_page_scrolled_at_the_key_does_not_rest_on_a_tree_read_over_it(self):
        self.quiet_on(slide(1000, 1))
        self.see(scrolled(2000, 1, 900), slide(KEY - 10, 2, read=150))
        self.press()
        self.assertEqual(self.loads(), ['Slide 1'])

    def test_a_page_scrolled_at_the_key_rests_on_the_last_tree_at_the_top_read_before_it(self):
        self.quiet_on(slide(1000, 1))
        self.see(slide(2000, 2), scrolled(3000, 2, 900), slide(KEY - 10, 3, read=150))
        self.press()
        self.assertEqual(self.loads()[-1], 'Slide 2')

    def test_a_key_of_before_the_keyed_tree_s_is_not_taken_for_its_own(self):
        self.quiet_on(slide(1000, 1))
        self.see(slide(2000, 2), keyed(2500, 2))
        self.see(slide(3000, 3))
        self.press(KEY)
        self.assertEqual(self.loads(), ['Slide 1', 'Slide 2'])

    def test_what_is_kept_for_a_key_does_not_reach_a_new_document(self):
        self.quiet_on(slide(1000, 1))
        self.see(slide(KEY + 50, 2), keyed(KEY + 60, 2))
        other = slide(KEY + 100, 7, url='http://x/b')
        other['nodes'][0].update(uid=100, docLoaded=False)      # nothing of it is a state yet
        self.see(other)
        self.assertIsNone(self.predictor.pages[1].quiet_at_keyed_tree)

    def test_nor_a_route(self):
        self.quiet_on(slide(1000, 1))
        self.see(slide(KEY + 50, 2), keyed(KEY + 60, 2))
        self.see(slide(KEY + 100, 7, url='http://x/b'))
        self.assertIsNone(self.predictor.pages[1].quiet_at_keyed_tree)

    def test_it_is_used_by_the_first_key_s_report_alone(self):
        self.quiet_on(slide(1000, 1))
        self.see(slide(KEY + 50, 2), keyed(KEY + 60, 2))
        self.press()
        self.assertIsNone(self.predictor.pages[1].quiet_at_keyed_tree)
        self.press(KEY + 500)
        self.assertEqual(self.loads(), ['Slide 1', 'Slide 2', 'Slide 1'])


if __name__ == '__main__': unittest.main()
