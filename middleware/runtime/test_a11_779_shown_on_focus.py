"""A11-779: a stop the tree reads `invisible` only because it was read after a menu closed is not `invisible` when the page says it was shown as it took the focus (page_script.py `LISTENER`, `shown`).

Pure tests of predictor/as_at_focus.py `focused_on` and `shown_on_focus` on a small snapshot."""
import os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from predictor import as_at_focus


def snapshot():
    link = {'ix': 1, 'uid': 'a', 'role': 'link', 'name': 'Contact', 'state': {'invisible': True, 'focusable': True, 'linked': True}}
    icon = {'ix': 2, 'uid': 'b', 'role': 'staticText', 'name': 'x', 'state': {'invisible': True}}
    other = {'ix': 3, 'uid': 'c', 'role': 'link', 'name': 'Other', 'state': {'invisible': True, 'focusable': True, 'linked': True}}
    return {'nodes': [{'ix': 0, 'uid': 'r', 'role': 'document', 'name': '', 'state': {}}, link, icon, other], 'focusIx': -1}


def states(shown):
    snap = snapshot()
    out = as_at_focus.focused_on(snap, snap['nodes'][1], shown=shown)
    return {n['uid']: n['state'] for n in out['nodes']}


class ShownOnFocus(unittest.TestCase):
    def test_only_a_page_that_says_shown_is_taken(self):
        self.assertIs(as_at_focus.shown_on_focus({'shown': True}), True)
        for event in ({'shown': False}, {'shown': None}, {}, None):
            with self.subTest(event=event):
                self.assertIsNone(as_at_focus.shown_on_focus(event))


class FocusedOn(unittest.TestCase):
    def test_a_stop_shown_as_it_took_the_focus_loses_invisible_and_keeps_the_rest(self):
        self.assertEqual(states(True)['a'], {'focusable': True, 'linked': True, 'focused': True, 'offscreen': False})

    def test_a_stop_not_said_to_be_shown_keeps_invisible(self):
        for shown in (None, False):
            with self.subTest(shown=shown):
                self.assertTrue(states(shown)['a']['invisible'])

    def test_nothing_but_the_focused_node_changes(self):
        after = states(True)
        self.assertTrue(after['b']['invisible'])
        self.assertTrue(after['c']['invisible'])

    def test_a_node_the_snapshot_already_has_visible_is_not_touched(self):
        snap = snapshot(); snap['nodes'][1]['state'] = {'focusable': True}
        out = as_at_focus.focused_on(snap, snap['nodes'][1], shown=True)
        self.assertEqual(out['nodes'][1]['state'], {'focusable': True, 'focused': True, 'offscreen': False})


if __name__ == '__main__':
    unittest.main()
