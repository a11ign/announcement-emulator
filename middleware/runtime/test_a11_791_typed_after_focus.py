"""A11-791: the first key a test types into a field, right after it moved the focus there (predictor/keys.py `typed_after`). A tree whose read ended after that key shows what was typed; how the move is told then
is predictor/control_note.py (test_a11_1110_typed.py)."""
import os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from predictor import keys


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



if __name__ == '__main__':
    unittest.main()
