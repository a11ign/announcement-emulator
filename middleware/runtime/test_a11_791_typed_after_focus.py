"""A11-791: a field's click is told as the tree held it when the test typed, and not as a tree read across the typing holds it (P1).

The worker reads a field's words before it types into it (`focusBefore`); a test types its first key 7 to 79 ms after the focus, and a tree takes 130 to 300 ms to read. The tree in force at `page.last` when the focus is answered
may therefore be one whose read ended after the key: it holds the field with what was typed (`123456`) and what the page made of it (`invalid entry`). Pure tests of predictor/keys.py `typed_after` and `before_typing` on small trees."""
import os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from predictor import as_at_focus, keys
from predictor import page as predictor_page
from predictor.predictor import Predictor

FIELD = 7      # the field's DOM node, as the browser numbers it


def tree(t, ms, value='', invalid=False, with_field=True):
    nodes = [{'ix': 0, 'uid': 'root', 'role': 'document', 'name': '', 'state': {}}]
    if with_field: nodes.append({'ix': 1, 'uid': 'f', 'backendId': FIELD, 'role': 'edit', 'name': 'Search', 'value': value, 'state': {'focusable': True, **({'invalidEntry': True} if invalid else {})}})
    return {'t': t, 'ms': ms, 'nodes': nodes, 'focusIx': -1}


def focus(t=1000): return {'e': 'focusin', 't': t, 'backendNodeId': FIELD, 'tag': 'input'}
def value(pair): return pair[1]['value']
def answer(trees, snap, key=1039): return as_at_focus.before_typing(list(trees), snap, snap['nodes'][1], focus(), key)      # (the tree that answers, the field's node in it)


def key(t, page=3, **more): return dict({'e': 'keydown', 'page': page, 't': t, 'key': '1', 'at': {'editable': True}}, **more)
def move(t, page=3, **more): return dict({'e': 'focusin', 'page': page, 't': t}, **more)
def noted(*events):
    typed = {}
    for e in events: keys.note_typed(typed, e)
    return typed


class TypedAfter(unittest.TestCase):
    def test_the_first_key_after_the_focus_is_the_one(self):
        self.assertEqual(keys.typed_after(noted(move(1000), key(1039), key(1060)), move(1000)), 1039)

    def test_a_key_that_is_not_typing_is_not_noted(self):
        for e in (key(1039, key='Tab'), key(1039, ctrl=True), key(1039, at={'editable': False}), key(1039, at=None)):
            with self.subTest(e=e):
                self.assertIsNone(keys.typed_after(noted(move(1000), e), move(1000)))

    def test_a_key_after_another_focus_move_is_not_this_ones(self):
        self.assertIsNone(keys.typed_after(noted(move(1000), move(1040), key(1060)), move(1000)))
        self.assertEqual(keys.typed_after(noted(move(1000), move(1040), key(1060)), move(1040)), 1060)

    def test_a_key_before_the_focus_is_not_looked_at(self):
        self.assertIsNone(keys.typed_after(noted(key(900), move(1000)), move(1000)))

    def test_another_page_or_none_is_none(self):
        self.assertIsNone(keys.typed_after(noted(key(1039, page=4)), move(1000)))
        self.assertIsNone(keys.typed_after({}, move(1000)))

    def test_a_key_of_another_document_is_not_this_ones(self):
        self.assertIsNone(keys.typed_after(noted(key(1039, doc='b')), move(1000, doc='a')))
        self.assertEqual(keys.typed_after(noted(key(1039, doc='a')), move(1000, doc='a')), 1039)
        self.assertEqual(keys.typed_after(noted(key(1039)), move(1000, doc='a')), 1039)      # a recording that does not name its document

    def test_only_the_newest_events_of_a_page_are_kept(self):
        typed = noted(*[key(1000 + n) for n in range(keys.TYPING_KEPT * 2)])
        self.assertEqual(len(typed[3]), keys.TYPING_KEPT)


class BeforeTyping(unittest.TestCase):
    def test_a_read_that_began_before_the_key_and_ended_after_it_is_not_the_answer(self):
        before, late = tree(900, 90), tree(1000, 300, value='123456')      # read 1000 to 1300: the key at 1039 is inside it
        found = answer([before, late], late, 1039)
        self.assertIs(found[0], before)
        self.assertEqual(value(found), '')

    def test_a_read_that_began_after_the_key_is_not_the_answer(self):
        before, late = tree(900, 90), tree(1050, 100, value='123456')
        self.assertIs(answer([before, late], late, 1039)[0], before)

    def test_what_the_typing_made_of_the_page_goes_with_it(self):
        before, late = tree(900, 90), tree(1000, 300, value='123456', invalid=True)
        found = answer([before, late], late, 1039)
        self.assertNotIn('invalidEntry', found[1]['state'])

    def test_a_tree_finished_between_the_focus_and_the_key_is_used(self):
        old, between, late = tree(800, 100), tree(1000, 20), tree(1010, 300, value='123456')      # `between` ended at 1020, before the key at 1039
        found = answer([old, between, late], late, 1039)
        self.assertIs(found[0], between)

    def test_no_earlier_tree_with_the_field_is_as_before(self):
        early, late = tree(900, 90, with_field=False), tree(1000, 300, value='123456')
        found = answer([early, late], late, 1039)
        self.assertIs(found[0], late)
        self.assertIs(found[1], late['nodes'][1])

    def test_a_tree_in_force_before_the_focus_is_not_passed(self):
        stale, before, late = tree(100, 50), tree(900, 90, with_field=False), tree(1000, 300, value='123456')
        self.assertIs(answer([stale, before, late], late, 1039)[0], late)      # `before` is the tree in force at the move: no further back

    def test_the_answer_that_ended_before_the_key_is_not_changed(self):
        done = tree(900, 90, value='')
        found = answer([done], done, 1039)
        self.assertIs(found[0], done)
        self.assertIs(found[1], done['nodes'][1])

    def test_no_typing_is_not_looked_at(self):
        late = tree(1000, 300, value='123456')
        self.assertEqual(value(answer([tree(900, 90), late], late, None)), '123456')


class ThroughThePredictor(unittest.TestCase):
    """The predictor's own event path: `on_page_event` notes the keys, and `answer_focus` tells the move from what it noted."""
    def predictor(self, page):
        p = Predictor.__new__(Predictor)
        p.events = []; p.typed = {}; p.pages = {}; p.page_time = None; p.report_focus = False; p.refused_events = set(); p.heard = {}; p.moves_heard = []; p.key_times = {}
        p.stats = {'focusEvents': 0, 'earlierTreeFocus': 0}; p.told = []
        p.move_focus = lambda page, snap, node, t, **more: p.told.append(snap) or True
        p.give_up = lambda e: None; p.record_lost = lambda e, cause: None
        return p

    def answer_with(self, typed_events):
        before, late = tree(900, 90), tree(1000, 300, value='123456')
        page = predictor_page.Page(3); page.trees = [before, late]; page.last = late; page.first_read_end = 990; page.focus_uid = None
        p = self.predictor(page)
        for e in typed_events: p.on_page_event(e)
        p.answer_focus(page, dict(focus(), page=3), final=True)
        return p.told[0], before, late

    def test_a_key_the_predictor_was_told_of_makes_the_move_be_told_from_the_tree_before_it(self):
        told, before, late = self.answer_with([key(1039)])
        self.assertIs(told, before)

    def test_with_no_key_told_the_move_is_told_from_the_newest_tree(self):
        told, before, late = self.answer_with([])
        self.assertIs(told, late)


if __name__ == '__main__':
    unittest.main()
