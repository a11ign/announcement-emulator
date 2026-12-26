"""A11-982: the Tab stops of the agreement measure that were still missed.

Step 1: a Tab that no `focusin` answered and no tree was read after is answered by the next key, which says where `document.activeElement` is; and a control that arrives in a shut box is off the screen.

No NVDA: the stand-ins of `test_a11_909_silent_tab.py`."""
import unittest

import predict
from test_a11_909_silent_tab import Telling, field, tree
from test_lost_events import key
from test_node_loss import node


def of(doc, t, focused=0): return dict(tree(t, focused), doc=doc)
def tab(t, doc='one'): return key(t, name='Tab', doc=doc)
def next_key(t, tag='BODY', doc='one'): return key(t, name='Tab', doc=doc, at={'tag': tag})


class TheNextKeyAnswers(Telling):
    def told(self, *steps):
        stats = self.run_page(*steps)
        return [stop for stop in self.stops() if stop[0] == 10], stats.get('untoldTabs', 0)

    def test_with_no_tree_in_between_a_key_on_the_body_tells_the_stop_on_the_document(self):
        self.assertEqual(self.told(of('one', 1), tab(10), next_key(30), of('one', 40)), ([(10, 0, [], 'what NVDA+Tab says')], 0))

    def test_a_tree_that_still_has_the_focus_on_an_element_says_the_documents_words(self):
        self.predictor.repeat_focus = lambda *_: f"focus on {self.predictor.doc.s.snap['focusIx']}"
        stops, _ = self.told(of('one', 1), dict(field(5), doc='one'), of('one', 6, focused=3), tab(10), next_key(30), of('one', 40))
        self.assertEqual(stops, [(10, 0, [], 'focus on 0')])

    def test_the_pages_own_tree_is_not_changed(self):
        seen = of('one', 6, focused=3)
        self.told(of('one', 1), seen, tab(10), next_key(30), of('one', 40))
        self.assertEqual((seen['focusIx'], seen['nodes'][0]['state']), (3, {}))

    def test_a_tree_in_between_that_has_the_focus_nowhere_does_not_answer(self):
        stops, untold = self.told(of('one', 1), tab(10), of('one', 20, focused=-1), next_key(30), of('one', 40))
        self.assertEqual((stops, untold), ([(10, 0, [], 'what NVDA+Tab says')], 0))

    def test_a_tree_whose_read_had_not_ended_by_the_next_key_does_not_answer_over_it(self):
        next_stop = dict(of('one', 29, focused=1), ms=100)      # its read began before the next key and ended after it: it has the next Tab's focus
        stops, untold = self.told(of('one', 1), dict(field(5), doc='one'), of('one', 6, focused=3), tab(10), next_stop, next_key(30), of('one', 140))
        self.assertEqual((stops, untold), ([(10, 0, [], 'what NVDA+Tab says')], 0))

    def test_a_tree_in_between_that_has_the_focus_on_another_element_still_decides(self):
        self.assertEqual(self.told(of('one', 1), dict(field(5), doc='one'), of('one', 6, focused=3), tab(10), of('one', 20, focused=1), next_key(30), of('one', 40)), ([], 1))

    def test_a_tree_whose_read_had_not_ended_by_the_next_key_decides_nothing_where_that_key_is_not_on_the_body(self):
        next_document = dict(of('one', 29), ms=100)      # it has the document, where the next Tab moved the focus
        self.assertEqual(self.told(of('one', 1), dict(field(5), doc='one'), of('one', 6, focused=3), tab(10), next_document, next_key(30, tag='INPUT'), of('one', 140)), ([], 1))

    def test_another_tag_leaves_it_untold(self):
        self.assertEqual(self.told(of('one', 1), tab(10), next_key(30, tag='INPUT'), of('one', 40)), ([], 1))

    def test_a_key_that_says_nothing_of_the_focus_leaves_it_untold(self):
        self.assertEqual(self.told(of('one', 1), tab(10), tab(30), of('one', 40)), ([], 1))

    def test_a_key_of_another_document_leaves_it_untold(self):
        self.assertEqual(self.told(of('one', 1), tab(10), next_key(30, doc='two'), of('one', 40)), ([], 1))

    def test_a_key_heard_in_a_frame_leaves_it_untold(self):
        self.assertEqual(self.told(of('one', 1), tab(10), next_key(30, doc=None), of('one', 40)), ([], 1))

    def test_a_late_focusin_is_still_the_only_stop(self):
        self.assertEqual(self.told(of('one', 1), tab(10), dict(field(12), doc='one'), next_key(30), of('one', 40, focused=3))[1], 0)
        self.assertNotIn((10, 0, [], 'what NVDA+Tab says'), self.stops())


class AShutBox(unittest.TestCase):
    def off_screen(self, shown, **clip):
        before = {'t': 1, 'ms': 1, 'nodes': [node(0, 'rootWebArea')], 'focusIx': 0}
        after = {'t': 500, 'ms': 1, 'nodes': [node(0, 'rootWebArea', childrenIx=[1]), node(1, 'button', 'Play', **clip)], 'focusIx': 1}
        return predict.stays_off_screen([before, after], after['nodes'][1], {'t': 10, 'shown': shown})

    def test_a_node_that_arrives_shut_in_and_not_shown_is_off_screen(self):
        self.assertTrue(self.off_screen(False, clippedBy=7, clippedShut=True))

    def test_the_tree_it_is_told_from_answers_where_none_was_read_since_the_browser_could_have_scrolled(self):
        before = {'t': 1, 'ms': 1, 'nodes': [node(0, 'rootWebArea')], 'focusIx': 0}
        told_from = {'t': 10, 'ms': 1, 'nodes': [node(0, 'rootWebArea', childrenIx=[1]), node(1, 'button', 'Play', clippedBy=7, clippedShut=True)], 'focusIx': 1}
        self.assertTrue(predict.stays_off_screen([before, told_from], told_from['nodes'][1], {'t': 10, 'shown': False}))

    def test_one_the_page_says_was_shown_is_not(self):
        self.assertFalse(self.off_screen(True, clippedBy=7, clippedShut=True))

    def test_one_the_page_could_not_answer_for_is_not(self):
        self.assertFalse(self.off_screen(None, clippedBy=7, clippedShut=True))

    def test_one_with_no_shut_box_is_not(self):
        self.assertFalse(self.off_screen(False))
        self.assertFalse(self.off_screen(False, clippedBy=7, clippedShut=False))


if __name__ == '__main__': unittest.main()
