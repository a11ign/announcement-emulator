"""A11-1093: a stop NVDA reached by its own Tab is told as `setFocus()` leaves the element, not as the browser's later Tab does.

After Control+Home NVDA's Tab focuses the node after its caret itself (`_tabOverride`, browseMode.py:2121-2170 of release-2026.3.2), and Chromium's focus action is `element->Focus(FocusParams(kUserGesture))`
(ax_node_object.cc `OnNativeFocusAction`, 159.0.8154.6): the selection is restored (`kRestore`), where a Tab resets it and so selects a field's text (html_input_element.cc `UpdateSelectionOnFocus`). The test's
browser is not moved, so the stop can be answered from a tree read after the browser's own next Tab reached the element: that arrival lends the stop nothing.

`fixtures/a11-1093/first-stop/nvda.json` is what the fleet's NVDA 2026.3.2 said of the Tab stops of `sample-suite/pages/a11-1093/first-stop/` (jobs fj-20261228T185704Z-142fe3 and fj-20261228T191014Z-01b512, two boxes, both
passes alike). The trees here are of the test's own, shaped like those pages. Real NVDA runs (ADR 0021)."""
import json, os, unittest

from predictor.tabs import as_nvdas_focus_leaves
from test_aria_hidden import HAVE
from test_a11_797_tab_from_the_caret import URL, focusin, lost, node, page, run, tab, text, told
from test_a11_1084_walk_start import control_home

with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'fixtures', 'a11-1093', 'first-stop', 'nvda.json'), encoding='utf-8') as f: NVDA = json.load(f)

DESCRIBED = {'description': 'opens the handbook', 'descriptionFrom': 'ariaDescribedBy'}


def top_link(): return node(1, 'link', 'Top of the page', focusable=True)


def field(**extra): return node(2, 'textField', 'Crate', focusable=True, value='parser', state={'editable': True}, **extra)


def handbook(**extra): return node(2, 'link', 'Handbook', focusable=True, url=URL + '#handbook', **extra)


def first_stop(records): return [r['repeatFocus'] for r in records if r['kind'] == 'speech' and r['cause'] == 'focus' and r['node']['uid'] == 102]


def answered_late(body, arrived):
    """What NVDA+Tab says at the first stop of a page whose first Tab the browser takes to its top link, where no tree answers that move until the browser's second Tab has reached the element: `arrived` is `body` as
    that tree has it."""
    return first_stop(run(('snap', page(*body)), ('page', tab(200)), ('page', focusin(1, 201)), ('page', tab(300)), ('page', focusin(2, 301)), ('snap', page(*arrived, focus=2, t=350)), reportFocus=True))


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class TheStopNvdasTabReached(unittest.TestCase):
    def test_a_fields_text_is_not_selected_by_it(self):
        """18151: `parser`, where a Tab of the browser's says `selected parser`."""
        said = answered_late((top_link(), field()), (top_link(), field(textSelStart=0, textSelEnd=6)))
        self.assertEqual(said, NVDA['field'][:1])

    def test_a_description_the_browsers_tab_brought_is_not_said(self):
        """18180: the page describes the element only where it heard the Tab, which NVDA does not send on."""
        self.assertEqual(answered_late((top_link(), handbook()), (top_link(), handbook(**DESCRIBED))), NVDA['keyed'][:1])

    def test_what_else_the_focus_did_to_the_element_is_said(self):
        """The page's focus handlers run for NVDA's `setFocus()` too: only the selection and the description of the browser's arrival are set aside."""
        said = answered_late((top_link(), field()), (top_link(), field(textSelStart=0, textSelEnd=6, restriction='readOnly')))
        self.assertEqual(said, ['Crate, edit, focused, read only, parser'])

    def test_where_the_tests_focus_follows_nvdas_the_description_of_any_focus_is_said(self):
        """`followNvdaFocus`: the browser's focus goes where NVDA's does, so what the page gives at that focus is there to read."""
        body = (top_link(), handbook())
        arrival = dict(focusin(2, 201), axName='Handbook', axDescription='opens the handbook', axDescriptionFrom='ariaDescribedBy')
        records = run(('snap', page(*body)), ('page', tab(200)), ('page', arrival), ('snap', page(top_link(), handbook(**DESCRIBED), focus=2, t=250)), reportFocus=True)
        self.assertEqual(first_stop(records), NVDA['described'][:1])


def tree(t, focus, *held, backends=None):
    """A tree read at `t`, the browser's focus on the DOM node `focus`, of a document that holds `held`: each a DOM node or a (DOM node, its fields) pair, one inside the one before it. Its `uid`s are positions, as a frame's are."""
    held = [entry if isinstance(entry, tuple) else (entry, {}) for entry in held]
    nodes = [{'ix': ix, 'uid': ix, 'backendId': backend, 'childrenIx': [ix + 1] if ix < len(held) else [], **fields} for ix, (backend, fields) in enumerate([(0, {}), *held])]
    return {'t': t, 'focusIx': next((n['ix'] for n in nodes if n['backendId'] == focus), 0), 'nodes': nodes}


def told_from(trees, answering, backend):
    """The fields of each DOM node as it is told, of the tree `trees[answering]` and the node `backend` in it."""
    snap = trees[answering]
    told, node = as_nvdas_focus_leaves(trees, snap, next(n for n in snap['nodes'] if n['backendId'] == backend))
    assert node in told['nodes']
    return {n['backendId']: {key: n[key] for key in ('textSelStart', 'description', 'value') if key in n} for n in told['nodes'][1:]}


class TheTreeThatTellsIt(unittest.TestCase):
    def test_the_answering_tree_where_the_browser_has_not_reached_the_element(self):
        trees = [tree(1, 0, 2), tree(2, 9, (2, {'description': 'd'}))]
        self.assertEqual(told_from(trees, 1, 2), {2: {'description': 'd'}})

    def test_the_selection_and_description_are_those_of_the_newest_earlier_tree_without_the_focus(self):
        trees = [tree(1, 0, (2, {'description': 'old'})), tree(2, 0, (2, {'description': 'kept', 'value': 'a'})), tree(3, 2, (2, {'textSelStart': 0})),
                 tree(4, 2, (2, {'description': 'new', 'textSelStart': 0, 'value': 'b'}))]
        self.assertEqual(told_from(trees, 3, 2), {2: {'description': 'kept', 'value': 'b'}})

    def test_a_description_of_what_holds_the_element_is_set_aside_too(self):
        """18180: the page describes the link round the focus."""
        trees = [tree(1, 0, 1, 2), tree(2, 2, (1, {'description': 'new'}), 2)]
        self.assertEqual(told_from(trees, 1, 2), {1: {}, 2: {}})

    def test_a_holder_that_the_earlier_tree_has_not_keeps_its_own(self):
        trees = [tree(1, 0, 2), tree(2, 2, (1, {'description': 'new'}), 2)]
        self.assertEqual(told_from(trees, 1, 2)[1], {'description': 'new'})

    def test_the_element_is_found_by_its_dom_node_and_not_by_its_place(self):
        trees = [tree(1, 0, 1, (2, {'description': 'kept'})), tree(2, 2, (2, {'description': 'new'}))]
        self.assertEqual(told_from(trees, 1, 2), {2: {'description': 'kept'}})

    def test_no_tree_read_after_the_answering_one(self):
        trees = [tree(1, 0, (2, {'description': 'kept'})), tree(2, 2, (2, {'description': 'new'})), tree(3, 0, (2, {'description': 'later'}))]
        self.assertEqual(told_from(trees, 1, 2), {2: {'description': 'kept'}})

    def test_the_answering_tree_where_no_other_has_the_element_without_the_focus(self):
        trees = [tree(1, 0, 1), tree(2, 2, (2, {'description': 'new'}))]
        self.assertEqual(told_from(trees, 1, 2), {2: {'description': 'new'}})



def after_a_focus_on_load(focused, escape):
    """Which node is told first at the Tab after `escape` (the keys of an Escape press, or none) and NVDA's Control+Home, on a page of a line of text, a link, `focused` (node 3, which the load left the focus on) and
    a link: 2 where NVDA's own Tab went from its caret at the top, 4 where the browser's Tab went on from the focus."""
    body = (text(1, 'Harbour'), node(2, 'link', 'Tides', focusable=True), focused, node(4, 'link', 'Wind', focusable=True))
    pressed = [('page', tab(200, **keys)) for keys in escape]
    records = run(('snap', page(*body, focus=3, t=100)), ('page', focusin(3, 101)), *pressed, ('page', control_home(250)), ('page', tab(300)), ('page', focusin(4, 301)), ('snap', page(*body, focus=4, t=400)))
    return next(ix for ix, words in told(records) if ix != 3)


ESCAPE = ({'key': 'Escape'},)


def after_focus_mode_by_hand(escape):
    """As `after_a_focus_on_load`, the focus on a link and focus mode turned on by hand: (the node told first at the next Tab, whether NVDA sent the key on to the page)."""
    body = (text(1, 'Harbour'), node(2, 'link', 'Tides', focusable=True), node(3, 'link', 'Terms', focusable=True), node(4, 'link', 'Wind', focusable=True))
    pressed = [('page', tab(200, **keys)) for keys in escape]
    records = run(('snap', page(*body, focus=3, t=100)), ('page', focusin(3, 101)), ('focus mode by hand', None), *pressed, ('page', control_home(250)), ('page', tab(300)), ('page', focusin(4, 301)), ('snap', page(*body, focus=4, t=400)))
    return next(ix for ix, words in told(records) if ix != 3), {'kind': 'sent on'} in records


def typed_after_a_return(escape, returns=True):
    """What is said of a character typed into the editor the load left the focus on, after `escape`; with `returns`, the focus left it unheard and came back, as the walk does before it types."""
    body = (text(1, 'Harbour'), editor())
    pressed = [('page', tab(200, **keys)) for keys in escape]
    back = [('page', focusin(3, 300))] if returns else []
    records = run(('snap', page(*body, focus=3, t=100)), ('page', focusin(3, 101)), *pressed, *back, ('page', dict(tab(400, key='x'), at={'editable': True})), ('snap', page(*body, focus=3, t=500)))
    return [r['text'] for r in records if r['kind'] == 'speech' and r['cause'] == 'typed']


def editor(): return node(3, 'editableText', 'Editor', focusable=True, state={'editable': True, 'multiline': True})


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class TheEscapeBeforeTheWalk(unittest.TestCase):
    def test_in_the_focus_mode_of_a_field_focused_on_load_the_first_tab_is_the_browsers(self):
        self.assertEqual(after_a_focus_on_load(editor(), ()), 4)

    def test_escape_leaves_that_focus_mode_and_the_first_tab_is_nvdas(self):
        self.assertEqual(after_a_focus_on_load(editor(), ESCAPE), 2)

    def test_a_field_that_the_focus_comes_back_to_after_escape_is_typed_into_in_focus_mode(self):
        self.assertEqual(typed_after_a_return(ESCAPE), ['x'])

    def test_an_escape_in_browse_mode_leaves_a_report_of_the_same_node_no_stop(self):
        body = (text(1, 'Harbour'), node(2, 'link', 'Tides', focusable=True))
        records = run(('snap', page(*body, focus=2, t=100)), ('page', focusin(2, 101)), ('page', tab(200, key='Escape')), ('page', focusin(2, 300)), ('snap', page(*body, focus=2, t=400)))
        self.assertEqual(lost(records), [('focusin', 'same-node')])

    def test_a_field_that_nothing_brings_the_focus_back_to_stays_in_browse_mode(self):
        self.assertEqual(typed_after_a_return(ESCAPE, returns=False), [])

    def test_focus_mode_turned_on_by_hand_is_not_left_by_escape(self):
        """The state NVDA+Space leaves (`passThrough` and `disableAutoPassThrough`). The runtime calls NVDA's own `script_disablePassThrough`, which sends the key on to the page; the first Tab is still the browser's."""
        self.assertEqual(after_focus_mode_by_hand(ESCAPE), (4, True))

    def test_a_modified_escape_is_not_nvdas_gesture_and_the_mode_stays(self):
        self.assertEqual(after_a_focus_on_load(editor(), ({'key': 'Escape', 'shift': True},)), 4)

    def test_another_key_leaves_the_mode_as_it_is(self):
        self.assertEqual(after_a_focus_on_load(editor(), ({'key': 'F2'},)), 4)

    def test_a_menu_item_is_sent_the_key_and_the_mode_stays(self):
        """NVDA's `IGNORE_DISABLE_PASS_THROUGH_WHEN_FOCUSED_ROLES`: an ARIA menu gets Escape whatever the mode."""
        self.assertEqual(after_a_focus_on_load(node(3, 'menuItem', 'Open', focusable=True), ESCAPE), 4)

if __name__ == '__main__': unittest.main()
