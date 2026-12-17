"""A11-660: three words NVDA says of a Tab stop that the prediction left out, and the page that has them (sample-suite/pages/misses/focus-state.html).

* `off screen`: tried in a box wholly left of or above the page, and dropped by the keep rule (results/focus-state-a11-660/README.md). The replay keeps what the predictor already says of it.
* `expanded`: the page's focus handler opens a list as the field takes the focus, after the tree the move is spoken from was read (`predict.state_on_focus`, from the browser's `axExpanded`).
* `selected`: Chromium selects the text of a field that a Tab reaches (`textSel`, cdp.py `Resolution`).

The rules run over made-up trees with nothing built; the replay needs the emulator's virtualenv and NVDA's source, as test_replay.py's do."""
import os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cdp, predict
import test_cdp
from test_round3_tab_stops import button, tree_of
from test_node_loss import node
from test_replay import HAVE, replay

RECORDING = 'misses/devtools-focus-state'


def field(role='textField', **extra): return node(1, role, 'Receiving amount', htmlTag='input', backendId=1, **extra)


class StateAsTheFocusLeftIt(unittest.TestCase):
    """The tree the move is spoken from has the field as it was before the page's handlers ran."""
    def snap(self, *nodes, focus_ix=0):
        return tree_of(*nodes, focus_ix=focus_ix)

    def moved(self, snap, event, ix=1):
        return predict.focused_on(snap, snap['nodes'][ix], state=predict.state_on_focus(snap, snap['nodes'][ix], event))['nodes'][ix]

    def test_a_field_whose_text_the_browser_selected_has_the_selection(self):
        snap = self.snap(field(textSelStart=0, textSelEnd=0))
        moved = self.moved(snap, {'textSel': [0, 4]})
        self.assertEqual((moved['textSelStart'], moved['textSelEnd']), (0, 4))
        self.assertEqual(snap['nodes'][1]['textSelEnd'], 0)      # the snapshot itself is not changed

    def test_a_field_with_no_selection_or_a_caret_only_gets_nothing(self):
        for said in ({'textSel': [3, 3]}, {'textSel': None}, {}, {'textSel': [1]}):
            moved = self.moved(self.snap(field(textSelStart=0, textSelEnd=0)), said)
            self.assertEqual((moved['textSelStart'], moved['textSelEnd']), (0, 0), said)

    def test_only_a_text_field_has_a_selection(self):
        moved = self.moved(self.snap(button(1, 'Go')), {'textSel': [0, 4]})
        self.assertNotIn('textSelStart', moved)

    def test_a_list_the_page_opened_is_expanded_and_not_collapsed(self):
        moved = self.moved(self.snap(field('textFieldWithComboBox', state={'collapsed': True})), {'axExpanded': True})
        self.assertEqual((moved['state'].get('expanded'), 'collapsed' in moved['state']), (True, False))

    def test_a_list_the_page_closed_is_collapsed_and_not_expanded(self):
        moved = self.moved(self.snap(field('textFieldWithComboBox', state={'expanded': True})), {'axExpanded': False})
        self.assertEqual((moved['state'].get('collapsed'), 'expanded' in moved['state']), (True, False))

    def test_a_browser_that_said_nothing_of_it_leaves_the_state_as_read(self):
        moved = self.moved(self.snap(field('textFieldWithComboBox', state={'collapsed': True})), {})
        self.assertEqual((moved['state'].get('collapsed'), 'expanded' in moved['state']), (True, False))

    def test_a_tree_read_with_the_focus_on_the_node_is_left_as_read(self):
        """It has what the page did once it had the focus: the browser's answer is not laid over it."""
        snap = self.snap(field('textFieldWithComboBox', state={'focused': True, 'collapsed': True}, textSelStart=2, textSelEnd=2), focus_ix=1)
        self.assertEqual(predict.state_on_focus(snap, snap['nodes'][1], {'axExpanded': True, 'textSel': [0, 4]}), {})

    def test_the_other_nodes_are_left_as_they_were(self):
        snap = self.snap(button(1, 'Go', state={'collapsed': True}), field(), focus_ix=0); snap['nodes'][2]['ix'] = 2
        moved = predict.focused_on(snap, snap['nodes'][2], state={'state': {'expanded': True, 'collapsed': None}, 'fields': {}})
        self.assertEqual(moved['nodes'][1]['state'], {'collapsed': True})


class WhatTheBrowserSaidOfTheElement(unittest.TestCase):
    def said(self, properties=None, selection=None):
        own = {'backendDOMNodeId': 41, 'name': {'value': 'Search'}, 'chromeRole': {'value': 110}, **({} if properties is None else {'properties': properties})}
        return cdp.Resolution.what_is({'node': {'backendNodeId': 41}}, {'nodes': [own]}, None if selection is None else {'result': {'value': selection}})

    def test_an_expanded_property_is_said_as_it_is(self):
        self.assertIs(self.said([{'name': 'expanded', 'value': {'type': 'booleanOrUndefined', 'value': True}}])['axExpanded'], True)
        self.assertIs(self.said([{'name': 'expanded', 'value': {'type': 'booleanOrUndefined', 'value': False}}])['axExpanded'], False)

    def test_an_element_with_none_has_none(self):
        self.assertNotIn('axExpanded', self.said([{'name': 'focusable', 'value': {'value': True}}]))
        self.assertNotIn('axExpanded', self.said())

    def test_a_selection_is_said_as_start_and_end(self):
        self.assertEqual(self.said(selection=[0, 4])['textSel'], [0, 4])

    def test_an_element_with_no_selection_says_none(self):
        for selection in (None, 'x', [1], [None, None]): self.assertNotIn('textSel', self.said(selection=selection))

    def test_the_description_is_still_said_beside_them(self):
        own = {'backendDOMNodeId': 41, 'name': {'value': 'Search'}, 'chromeRole': {'value': 110}, 'description': {'value': 'Tips'}, 'properties': [{'name': 'expanded', 'value': {'value': True}}]}
        said = cdp.Resolution.what_is({'node': {'backendNodeId': 41}}, {'nodes': [own]}, {'result': {'value': [0, 2]}})
        self.assertEqual((said['axDescription'], said['axExpanded'], said['textSel']), ('Tips', True, [0, 2]))


class AskingTheBrowserForTheSelection(test_cdp.Resolving):
    """The selection is a third answer that the resolution waits for, bounded by the same timer."""
    def test_the_selection_is_asked_of_the_element_the_page_held_and_waited_for(self):
        self.answer('Runtime.evaluate', {'result': {'objectId': 'obj-1'}})
        asked = next(m for m in self.c.ws.sent if m['method'] == 'Runtime.callFunctionOn')
        self.assertEqual((asked['params']['objectId'], asked['params']['returnByValue']), ('obj-1', True))
        self.answer('DOM.describeNode', {'node': {'backendNodeId': 41}})
        self.assertEqual(self.told, [])      # the browser's answers are still wanted

    def test_the_event_says_the_selection_and_the_state_the_browser_had(self):
        self.answer('Runtime.evaluate', {'result': {'objectId': 'obj-1'}})
        self.answer('Runtime.callFunctionOn', {'result': {'value': [0, 4]}})
        self.answer('DOM.describeNode', {'node': {'backendNodeId': 41}})
        self.answer('Accessibility.getPartialAXTree', {'nodes': [{'backendDOMNodeId': 41, 'name': {'value': 'Receiving amount'}, 'chromeRole': {'value': 110}, 'properties': [{'name': 'expanded', 'value': {'value': True}}]}]})
        self.assertEqual(len(self.told), 1)
        self.assertEqual((self.told[0]['textSel'], self.told[0]['axExpanded']), ([0, 4], True))

    def test_a_selection_that_fails_leaves_the_field_out_and_the_rest_told(self):
        self.answer('Runtime.evaluate', {'result': {'objectId': 'obj-1'}})
        self.answer('Runtime.callFunctionOn', error='Object reference chain is too long')
        self.answer('DOM.describeNode', {'node': {'backendNodeId': 41}})
        self.answer('Accessibility.getPartialAXTree', {'nodes': [{'backendDOMNodeId': 41, 'name': {'value': 'x'}, 'chromeRole': {'value': 110}}]})
        self.assertEqual((self.told[0]['axName'], self.told[0]['resolution']), ('x', 'node'))
        self.assertNotIn('textSel', self.told[0])


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
@unittest.skipUnless(os.path.exists(os.path.join(HERE, 'fixtures', RECORDING + '.jsonl.gz')), 'the recording is of sample-suite/tests/misses/focus-state.spec.ts')
class Replay(unittest.TestCase):
    """The recording is of sample-suite/tests/misses/focus-state.spec.ts. The strings are NVDA's own for these shapes (results/tab-stop-causes/README.md, results/dev-loop/README.md pass 21)."""
    @classmethod
    def setUpClass(cls):
        records = sorted(replay(RECORDING, '--no-sweeps', '--report-focus')['records'], key=lambda r: r['t'])
        cls.stops = [r['repeatFocus'] for r in records if r['kind'] == 'speech' and r['cause'] == 'focus' and r['url'].endswith('focus-state.html')]

    def test_every_stop_is_told(self): self.assertEqual(len(self.stops), 6, self.stops)
    def test_a_skip_link_that_shows_itself_on_the_focus_is_not_off_screen(self): self.assertEqual(self.stops[0], 'Skip to main content, link, focused, linked, same page')
    def test_a_filled_field_says_its_selected_text(self): self.assertEqual(self.stops[1], 'Receiving amount, edit, focused, selected 0.93')
    def test_a_search_box_the_focus_opened_is_expanded_and_not_collapsed(self): self.assertEqual(self.stops[2], 'Search tasks and forms, combo box, focused, expanded, has auto complete, editable, blank')
    def test_a_skip_link_at_minus_9999_is_off_screen(self): self.assertEqual(self.stops[3], 'Skip back to content, link, focused, linked, off screen, same page')
    def test_a_link_in_an_off_canvas_drawer_is_off_screen(self): self.assertEqual(self.stops[4], 'Menu link, link, focused, linked, off screen')
    def test_a_link_on_the_screen_is_not(self): self.assertEqual(self.stops[5], 'Last link, link, focused, linked')


if __name__ == '__main__': unittest.main()
