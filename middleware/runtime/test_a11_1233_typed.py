"""A11-1233, step 2: a key a test typed is told, or a `lost` record says it was not; and a field is not told with the letters a test typed into it after the focus.

NVDA echoes a typed character in focus mode alone. A key typed into a field that has the focus while its document is in browse mode had no record at all (predictor/answers.py `hear_key`).

A tree is read on a connection of its own, so one that shows typed letters can reach the runtime before the `keydown` that typed them: no key is known, and the tree stood against the page's note of the field
(predictor/control_note.py `as_noted`). The words of the whole predictor are over hand-made trees."""
import unittest

from predictor import control_note
from test_a11_797_tab_from_the_caret import focusin, lost, node, page, run, tab, text
from test_a11_1110_typed import FIELD, NOTED_AT, tree
from test_aria_hidden import HAVE


def noted(kind, value='hello'): return {'e': kind, 't': NOTED_AT, 'control': {'value': value}}


def value_told(snap, report, typed_at=None):
    return control_note.as_noted(snap, snap['nodes'][1], report, FIELD, typed_at)[1]['value']


class ATreeThatReadsOtherThanThePageNoted(unittest.TestCase):
    AFTER = NOTED_AT + 1

    def test_where_no_key_is_known_a_note_of_nvda_s_moment_tells_the_value(self):
        for kind in ('at-focus', 'reading'):
            self.assertEqual(value_told(tree(self.AFTER, 90, 'zqhello'), noted(kind)), 'hello', kind)

    def test_the_focusin_s_own_note_leaves_the_tree_s(self):
        """The page's handlers have not all run: the tree may read what one of them wrote."""
        self.assertEqual(value_told(tree(self.AFTER, 90, 'formatted'), noted('focusin')), 'formatted')

    def test_a_value_the_page_noted_as_empty_counts(self):
        self.assertEqual(value_told(tree(self.AFTER, 90, 'zq'), noted('reading', '')), '')

    def test_a_tree_read_before_the_known_key_stands(self):
        self.assertEqual(value_told(tree(self.AFTER, 20, 'the page s own'), noted('reading'), typed_at=NOTED_AT + 100), 'the page s own')

    def test_a_number_the_tree_writes_its_own_way_is_the_same_number(self):
        snap = tree(self.AFTER, 90, '7', role='spinButton')
        self.assertIs(control_note.as_noted(snap, snap['nodes'][1], noted('reading', '007'), FIELD, None)[0], snap)
        self.assertEqual(value_told(tree(self.AFTER, 90, '17', role='spinButton'), noted('reading', '7')), '7')

    def test_a_note_with_no_value_leaves_the_tree_standing(self):
        snap = tree(self.AFTER, 90, 'kept')
        self.assertIs(control_note.as_noted(snap, snap['nodes'][1], {'e': 'reading', 't': NOTED_AT, 'control': {'required': True}}, FIELD, None)[0], snap)

    def test_a_rich_editor_s_tree_stands(self):
        """Its noted text is `innerText`, which differs from the tree's texts for reasons other than typing."""
        snap = tree(self.AFTER, 90, 'shown', nonAtomicTextFieldRoot=True)
        self.assertIs(control_note.as_noted(snap, snap['nodes'][1], noted('reading', 'shown and hidden'), FIELD, None)[0], snap)


def field(value='hello'): return node(3, 'textField', 'Notes', focusable=True, value=value, state={'editable': True})


def link(): return node(2, 'link', 'Tides', focusable=True)


def key(t, editable=True, name='x'): return dict(tab(t, key=name), at={'editable': editable})


def typing(*events, focus=3):
    """The records of a page whose field (node 3) the load left the focus on and a `focusin` told, and then `events`."""
    body = (text(1, 'Harbour'), link(), field())
    return run(('snap', page(*body, focus=focus, t=100)), ('page', focusin(focus, 101)), *events, ('snap', page(*body, focus=focus, t=500)))


def echoed(records): return [r['text'] for r in records if r['kind'] == 'speech' and r['cause'] == 'typed']


ESCAPE = ('page', tab(200, key='Escape'))


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class AKeyTypedIntoAField(unittest.TestCase):
    def test_in_focus_mode_it_is_echoed_and_nothing_is_lost(self):
        records = typing(('page', key(400)))
        self.assertEqual((echoed(records), lost(records)), (['x'], []))

    def test_in_browse_mode_it_is_lost_as_not_echoed(self):
        records = typing(ESCAPE, ('page', key(400)))
        self.assertEqual((echoed(records), lost(records)), ([], [('keydown', 'not-echoed')]))

    def test_a_date_or_time_field_with_no_echo_is_lost_too(self):
        """Chromium's tree does not call them editable."""
        for role in ('date', 'dateTime', 'inputTime'):
            body = (text(1, 'Harbour'), node(3, role, 'Day', focusable=True))
            records = run(('snap', page(*body, focus=3, t=100)), ('page', focusin(3, 101)), ('page', key(400, name='1')), ('snap', page(*body, focus=3, t=500)))
            self.assertEqual(lost(records), [('keydown', 'not-echoed')], role)

    def test_a_command_key_outside_a_field_is_not_lost(self):
        """NVDA does not echo a single-letter command either."""
        self.assertEqual(lost(typing(('page', key(400, editable=False)), focus=2)), [])

    def test_a_command_key_while_a_field_has_the_focus_is_not_lost(self):
        """The key went to something that is not typed into."""
        self.assertEqual(lost(typing(ESCAPE, ('page', key(400, editable=False)))), [])

    def test_a_field_the_focus_was_not_told_on_is_not_claimed(self):
        self.assertEqual(lost(typing(('page', key(400)), focus=2)), [])


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class TheTreeAheadOfItsKey(unittest.TestCase):
    """The order the runtime can be given them in: the focus, what the page notes at NVDA's moments, a tree that shows the letters, and only then the keys."""
    def said(self, reports, **options):
        arrival = dict(focusin(3, 201), stop='d:1', control={'value': 'hello'})
        notes = [('page', {'e': kind, 'page': 1, 't': 210, 'stop': 'd:1', 'ended': 'still', 'control': {'value': 'hello'}}) for kind in reports]
        records = run(('snap', page(link(), field(), focus=0, t=100)), ('page', arrival), *notes, ('snap', page(link(), field('zqhello'), focus=3, t=250)),
                      ('page', key(260, name='z')), ('page', key(270, name='q')), **options)
        return [(r['text'], r.get('repeatFocus')) for r in records if r['kind'] == 'speech' and r['cause'] == 'focus']

    def test_the_field_is_told_as_it_was_at_the_focus(self):
        self.assertEqual(self.said(['at-focus', 'reading'], reportFocus=True), [('Notes, edit, hello', 'Notes, edit, focused, hello')])

    def test_a_user_s_run_is_told_the_same(self):
        self.assertEqual(self.said(['at-focus']), [('Notes, edit, hello', None)])


if __name__ == '__main__': unittest.main()
