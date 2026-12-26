"""A11-909: the fleet records a stop for each Tab press of its walk, and Foresay only for a `focusin`. A Tab that moves the focus to no new element (to the document, or an editor or combo box that keeps it) was a stop the
agreement measure found missing. It is told from the tree read after the Tab, with what NVDA+Tab says of it and no utterance.

No NVDA: the predictor runs on the stand-ins of `test_node_loss.py`, which say nothing; NVDA+Tab is stood in for too, and so is `shapes`, which reads NVDA's source."""
import sys, types, unittest
from unittest import mock

from predictor import page
from predictor.predictor import Predictor
from test_lost_events import Predicting, focus, key, page_tree
from test_node_loss import node


def tree(t, focused=0):
    """The page's tree with a field, and the focus on node `focused` (0: the document)."""
    snap = page_tree(t)
    snap['nodes'].append(node(3, 'textFieldWithComboBox', 'Search', htmlTag='input', backendId=3))
    snap['nodes'][0]['childrenIx'].append(3)
    snap['focusIx'] = focused
    return snap


def field(t): return focus(t, tag='input', names=['Search'], backendNodeId=3)
def tab(t): return key(t, name='Tab')


class Telling(Predicting):
    REPORT_FOCUS = True

    def setUp(self):
        super().setUp()
        patch = mock.patch.dict(sys.modules, {'shapes': types.SimpleNamespace(shape_of=lambda phrase: ())}); patch.start(); self.addCleanup(patch.stop)      # `speak` imports it for a record
        self.predictor = Predictor(self.records.append, report_focus=self.REPORT_FOCUS)
        self.predictor.repeat_focus = lambda *_: 'what NVDA+Tab says'

    def stops(self): return [(r['t'], r['node']['uid'], r['utterances'], r['repeatFocus']) for r in self.records if r['kind'] == 'speech' and r['cause'] == 'focus']

    def run_page(self, *steps):
        """Each step is a tree (seen) or an event (heard)."""
        for step in steps: (self.predictor.on_snapshot if 'nodes' in step else self.predictor.on_page_event)(step)
        return self.predictor.finish()


class ASilentTab(Telling):
    def test_a_tab_to_nothing_is_a_stop_on_the_document(self):
        self.run_page(tree(1), tab(10), tree(20))
        self.assertEqual(self.stops(), [(10, 0, [], 'what NVDA+Tab says')])

    def test_a_tree_whose_read_began_in_the_keys_millisecond_answers(self):
        self.run_page(tree(1), tab(10), tree(10))
        self.assertEqual(self.stops(), [(10, 0, [], 'what NVDA+Tab says')])

    def test_a_field_that_keeps_the_focus_is_a_stop_again(self):
        self.run_page(tree(1), field(5), tree(6, focused=3), tab(10), tree(20, focused=3))
        self.assertEqual(self.stops(), [(10, 3, [], 'what NVDA+Tab says')])

    def test_it_is_told_before_the_next_tabs_move(self):
        self.run_page(tree(1), tab(10), tree(20), tab(30), field(31), tree(40, focused=3))
        self.assertEqual(self.stops(), [(10, 0, [], 'what NVDA+Tab says')])      # the field's own move says nothing on the stand-ins
        self.assertEqual([r['t'] for r in self.lost()], [31])

    def test_a_focusin_that_comes_late_is_the_only_stop(self):
        stats = self.run_page(tree(1), tab(10), tree(20), tree(700, focused=3), field(600), tree(800, focused=3))
        self.assertEqual((self.stops(), stats.get('untoldTabs', 0)), ([], 0))

    def test_a_focusin_that_waits_for_its_tree_is_the_only_stop(self):
        stats = self.run_page(tree(1), tab(10), field(11), tab(30), tree(40, focused=3))
        self.assertEqual(([t for t, *_ in self.stops() if t == 10], stats.get('untoldTabs', 0)), ([], 0))

    def test_a_move_long_after_the_key_is_not_the_tabs(self):
        self.run_page(tree(1), tab(10), tree(20), field(10 + page.LATE_FOCUS_MS + 1), tree(3000, focused=3))
        self.assertEqual([t for t, *_ in self.stops()], [10])

    def test_with_no_tree_read_after_the_tab_nothing_is_said_and_it_is_counted(self):
        stats = self.run_page(tree(1), tab(10))
        self.assertEqual((self.stops(), stats.get('untoldTabs', 0)), ([], 1))

    def test_a_tree_read_after_the_next_key_does_not_answer(self):
        stats = self.run_page(tree(1), tab(10), key(12, name='x'), tree(20))
        self.assertEqual((self.stops(), stats.get('untoldTabs', 0)), ([], 1))


class WhatElseTheStopKeeps(Telling):
    def test_a_key_of_a_document_that_a_reload_replaced_is_no_stop_of_the_new_one(self):
        self.run_page(dict(tree(1), doc='one'), dict(tree(20), doc='two'), dict(tab(10), doc='one'), dict(tree(30), doc='two'))
        self.assertEqual(self.stops(), [])

    def test_the_element_keeps_the_name_the_browser_gave_it_on_focus(self):
        def unnamed(t):
            snap = tree(t, focused=3)
            snap['nodes'][-1]['name'] = ''
            return snap
        self.run_page(tree(1), dict(field(5), axName='Search the site'), unnamed(6), tab(10), unnamed(20))
        self.assertEqual([r['node']['name'] for r in self.records if r['kind'] == 'speech' and r['t'] == 10], ['Search the site'])

    def test_a_browser_that_is_launched_again_still_gets_the_stop(self):
        for step in (tree(1), tab(10), tree(20)): (self.predictor.on_snapshot if 'nodes' in step else self.predictor.on_page_event)(step)
        self.predictor.restart()
        self.assertEqual(self.stops(), [(10, 0, [], 'what NVDA+Tab says')])


class ATestsOwnReport(Telling):
    REPORT_FOCUS = False

    def test_nothing_is_recorded(self):
        stats = self.run_page(tree(1), tab(10), tree(20))
        self.assertEqual((self.stops(), stats.get('untoldTabs', 0)), ([], 0))


if __name__ == '__main__': unittest.main()
