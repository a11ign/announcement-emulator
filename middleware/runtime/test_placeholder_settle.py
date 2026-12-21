"""A11-778: a placeholder the page clears a moment after the focus. The rules of placeholder_settle.py and the way predict.py holds a move for them, over synthetic trees (nothing built)."""
import os, subprocess, sys, time, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import predict
from placeholder_settle import PLACEHOLDER_SETTLED_MS, waits_for_placeholder, placeholder_on_focus
from test_focus_trees import Moving
from test_lost_events import focused, page_tree
from test_node_loss import node

LATE = 5 + PLACEHOLDER_SETTLED_MS      # the move is at 5 ms; a tree read at this time is the first that shows the page after the page's timers


def field(placeholder, backend=7):
    extra = {'placeholder': placeholder} if placeholder else {}
    return node(backend, 'edit', 'Victor twenty', backendId=backend, htmlTag='input', **extra)


def tree_of(t, *nodes):
    snap = page_tree(t)
    snap['nodes'] += list(nodes)
    snap['nodes'][0]['childrenIx'] += [n['ix'] for n in nodes]
    return predict.index_children(snap)


class WhetherAMoveWaits(unittest.TestCase):
    EVENT = {'t': 5, 'backendNodeId': 7}

    def test_a_node_with_a_placeholder_waits_while_no_tree_is_that_long_after_the_move(self):
        trees = [tree_of(1, field('Victor twenty')), tree_of(LATE - 1, field('Victor twenty'))]
        self.assertTrue(waits_for_placeholder(trees, trees[0]['nodes'][-1], self.EVENT))

    def test_it_stops_waiting_at_the_first_tree_read_that_long_after_the_move(self):
        trees = [tree_of(1, field('Victor twenty')), tree_of(LATE, field(''))]
        self.assertFalse(waits_for_placeholder(trees, trees[0]['nodes'][-1], self.EVENT))

    def test_a_node_with_no_placeholder_does_not_wait(self):
        trees = [tree_of(1, field(''))]
        self.assertFalse(waits_for_placeholder(trees, trees[0]['nodes'][-1], self.EVENT))

    def test_a_move_that_names_no_dom_node_does_not_wait(self):
        trees = [tree_of(1, field('Victor twenty'))]
        self.assertFalse(waits_for_placeholder(trees, trees[0]['nodes'][-1], {'t': 5}))


class TheModule(unittest.TestCase):
    def test_it_loads_before_predict_does(self):
        out = subprocess.run([sys.executable, '-I', '-c', f'import sys; sys.path.insert(0, {HERE!r}); import placeholder_settle'], capture_output=True, text=True)
        self.assertEqual(out.returncode, 0, out.stderr[-500:])


class AFieldNamedByItsPlaceholder(unittest.TestCase):
    def test_it_does_not_wait_and_nothing_is_laid_over_it(self):
        named = dict(field('Search'), nameFrom='placeholder')
        trees = [tree_of(1, named), tree_of(LATE, field(''))]
        event = {'t': 5, 'backendNodeId': 7}
        self.assertFalse(waits_for_placeholder(trees[:1], trees[0]['nodes'][-1], event))
        self.assertEqual(placeholder_on_focus(trees, trees[0]['nodes'][-1], event), {})

    def test_nothing_is_laid_over_a_move_that_names_no_dom_node(self):
        trees = [tree_of(1, field('Victor twenty')), tree_of(LATE, field(''))]
        self.assertEqual(placeholder_on_focus(trees, trees[0]['nodes'][-1], {'t': 5}), {})


class WhatIsLaidOver(unittest.TestCase):
    EVENT = {'t': 5, 'backendNodeId': 7}

    def over(self, was, *then):
        trees = [tree_of(1, field(was))] + [tree_of(t, field(p)) for t, p in then]
        return placeholder_on_focus(trees, trees[0]['nodes'][-1], self.EVENT)

    def test_nothing_where_no_tree_was_read_that_long_after_the_move(self):
        self.assertEqual(self.over('Victor twenty', (10, '')), {})

    def test_the_placeholder_is_removed_where_the_later_tree_has_none(self):
        self.assertEqual(self.over('Victor twenty', (10, ''), (LATE, '')), {'placeholder': None})

    def test_the_later_trees_placeholder_where_the_page_changed_it(self):
        self.assertEqual(self.over('Victor twenty', (LATE, 'Other words')), {'placeholder': 'Other words'})

    def test_nothing_where_the_later_tree_has_the_same_placeholder(self):
        self.assertEqual(self.over('Victor twenty', (LATE, 'Victor twenty')), {})

    def test_nothing_for_a_node_that_has_no_placeholder_whatever_the_later_tree_says(self):
        self.assertEqual(self.over('', (LATE, 'Appeared')), {})

    def test_nothing_where_the_later_tree_does_not_have_the_node(self):
        trees = [tree_of(1, field('Victor twenty')), tree_of(LATE)]
        self.assertEqual(placeholder_on_focus(trees, trees[0]['nodes'][-1], self.EVENT), {})


class AMoveToAFieldThatHasAPlaceholder(Moving):
    def say(self, cause, t, page, node, action, report=False, tree_at=None):
        if cause == 'focus':
            held = next(n for n in self.predictor.doc.s.snap['nodes'] if n['uid'] == node['uid'])
            self.said.append(held.get('placeholder'))
        return super().say(cause, t, page, node, action, report=report, tree_at=tree_at)

    def setUp(self):
        super().setUp()
        self.said = []
        self.order = []
        self.predictor.on_key = lambda page, e: self.order.append(('key', len(self.said)))

    def read(self, t, placeholder): self.predictor.on_snapshot(tree_of(t, field(placeholder)))

    def tab(self, t=5): self.hear(focused(t, 'Victor twenty', 7))

    def test_it_is_told_from_the_tree_after_the_page_cleared_the_placeholder(self):
        self.read(1, 'Victor twenty'); self.tab(); self.read(60, 'Victor twenty'); self.read(LATE, '')
        self.predictor.finish()
        self.assertEqual(self.said, [None])

    def test_it_is_held_while_no_tree_is_that_long_after_the_move(self):
        self.read(1, 'Victor twenty'); self.tab(); self.read(90, 'Victor twenty')
        self.assertEqual(self.said, [])
        self.assertEqual(len(self.predictor.events), 1)

    def test_it_is_told_with_the_placeholder_where_no_later_tree_comes_before_the_settle_time(self):
        self.read(1, 'Victor twenty'); self.tab()
        self.predictor.settle_events(time.time())
        self.assertEqual(self.said, ['Victor twenty'])

    def test_a_field_with_no_placeholder_is_told_at_once(self):
        self.read(1, ''); self.tab(); self.read(10, '')
        self.assertEqual(self.said, [None])

    def test_a_placeholder_that_never_changes_is_said_once_a_tree_that_late_is_read(self):
        self.read(1, 'Victor twenty'); self.tab(); self.read(LATE, 'Victor twenty')
        self.predictor.finish()
        self.assertEqual(self.said, ['Victor twenty'])

    def test_a_key_typed_after_the_tab_is_answered_after_the_focus_stop(self):
        self.read(1, 'Victor twenty'); self.tab()
        self.hear({'e': 'keydown', 't': 20, 'url': 'http://x/', 'pageUrl': 'http://x/', 'key': 'a'})
        self.read(90, 'Victor twenty')
        self.assertEqual(self.order, [])
        self.read(LATE, '')
        self.predictor.finish()
        self.assertEqual((self.said, self.order), ([None], [('key', 1)]))


if __name__ == '__main__': unittest.main()
