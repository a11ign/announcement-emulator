"""A11-1171: a node's click action is Chromium's (`AXNodeObject::IsClickable`, ax_node_object.cc:3273, 160.0.8195.19), not DOMSnapshot's `isClickable` (`Node::WillRespondToMouseClickEvents`), which is also true of a
drawn <object> or <embed> and of everything in editable content whatever listens, and which says nothing of a native control's listeners. The page is asked about those."""
import json, pathlib, subprocess, sys, unittest
from unittest import mock

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import axtree, frame_tree, page_raw
from page_dom import Dom
from test_cdp import reader


def snapshot(*elements):
    """A DOMSnapshot of one document from (tag, parent's place, attributes), each flagged clickable and numbered from 100."""
    strings = []
    def number(text):
        if text not in strings: strings.append(text)
        return strings.index(text)
    nodes = {'nodeName': [number(tag.upper()) for tag, _, _ in elements], 'nodeType': [1] * len(elements), 'parentIndex': [parent for _, parent, _ in elements],
             'backendNodeId': list(range(100, 100 + len(elements))), 'attributes': [[number(x) for pair in attrs.items() for x in pair] for _, _, attrs in elements],
             'isClickable': {'index': list(range(len(elements)))}}
    return {'strings': strings, 'documents': [{'baseURL': -1, 'nodes': nodes, 'layout': {'nodeIndex': [], 'text': [], 'styles': [], 'bounds': []}}]}


def clickable(page, listeners=(), deaf=()):
    dom = Dom(page, listeners, deaf=deaf)
    return [dom.get(backend)['clickable'] for backend in dom.elements]


class TheFlagWhereItDoesNotSayWhatThePageListensFor(unittest.TestCase):
    def test_a_plug_in_element_is_clickable_only_with_a_listener(self):
        page = snapshot(('object', -1, {}), ('embed', -1, {}), ('div', -1, {}))
        self.assertEqual(clickable(page), [False, False, True])      # the <div>'s flag is the listener test
        self.assertEqual(clickable(page, listeners=[100, 101]), [True, True, True])

    def test_what_is_in_editable_content_is_clickable_only_with_a_listener(self):
        page = snapshot(('div', -1, {'contenteditable': ''}), ('p', 0, {}), ('b', 1, {}), ('div', 0, {'contenteditable': 'false'}), ('p', 3, {}), ('div', 3, {'contenteditable': 'PLAINTEXT-ONLY'}),
                        ('p', -1, {'contenteditable': 'nonsense'}))
        self.assertEqual(clickable(page), [False, False, False, True, True, False, True])
        self.assertEqual(clickable(page, listeners=[102])[2], True)

    def test_an_element_the_page_says_does_not_listen_is_not_clickable(self):
        """`designMode` makes a document editable with no attribute to read it by."""
        page = snapshot(('body', -1, {}), ('p', 0, {}))
        self.assertEqual(clickable(page, listeners=[101], deaf=[100]), [False, True])

    def test_the_answer_reaches_the_elements(self):
        page = snapshot(('body', -1, {}), ('p', 0, {}))
        self.assertEqual([Dom.of({'dom': page, 'page': {}, 'listeners': [], 'deaf': [101]}).get(n)['clickable'] for n in (100, 101)], [True, False])


class TheAnswerOfAPageThatWritesArraysItsOwnWay(unittest.TestCase):
    def test_the_list_written_as_a_string_is_read(self):
        page = snapshot(('object', -1, {}))
        answer = lambda told: page_raw.page_listeners({'result': {'value': json.dumps(told)}}, page)
        self.assertEqual(answer({'count': 1, 'asked': '[[0, 1]]'}), ([100], []))


class AnAnswerThatCannotBeRead(unittest.TestCase):
    PAGE = (('object', -1, {}), ('div', -1, {'contenteditable': ''}), ('label', -1, {}))

    def test_it_is_told_from_a_page_that_listens_for_nothing(self):
        page = snapshot(('object', -1, {}))
        told = lambda value: {'result': {'value': json.dumps(value)}}
        for answer in ({}, {'result': {'type': 'object'}, 'exceptionDetails': {}}, told({'count': 1}), told({'count': 1, 'asked': 'no list'}), told({'count': 1, 'asked': [[7, 1]]})):
            with self.assertRaisesRegex(ValueError, 'did not say what it listens for', msg=answer): page_raw.page_listeners(answer, page)

    def test_the_flags_word_stands_as_it_did_before_the_page_was_asked(self):
        """On a <label> the flag tells of the browser's own behaviour, so it alone never made one clickable."""
        page = snapshot(*self.PAGE)
        answers = [{}, {'nodes': []}, page, {}, {'result': {'value': '{}'}}, {'frameTree': {'frame': {'id': 'main'}}}, {'exceptionDetails': {}}]
        raw = page_raw.fetch(lambda commands: answers)
        self.assertIn('did not say what it listens for', raw['unheard'])
        dom = Dom.of(raw)
        self.assertEqual([dom.get(backend)['clickable'] for backend in dom.elements], [True, True, False])

    def test_the_runtime_counts_it_tells_it_and_still_hands_the_tree_on(self):
        c = reader(); said, trees = [], []; c.on_read_failed = said.append; c.on_tree = trees.append; c.target_of = {'s': 't'}; c.url_of = {'t': 'http://x/'}
        def read(session, target, generation, cost):
            cost['unheard'] = 'ValueError: the page did not say'
            return {'nodes': [{}, {}]}
        c._read = read
        c._serve('s', {'tick'})
        self.assertEqual([(body['url'], body['error']) for body in said], [('http://x/', 'ValueError: the page did not say')])
        self.assertEqual((c.reads['failed'], len(trees)), (1, 1))

    def test_a_frames_unread_answer_is_told_with_the_pages(self):
        c = reader(); c.frames = {'f': {'id': 'frame', 'number': 1}}; c.focus_frame = {'s': 'f'}; c.call_many = lambda commands, session: [{'backendNodeId': 1}]
        cost = {}
        with mock.patch.object(page_raw, 'fetch', return_value={'unheard': 'ValueError: no'}), mock.patch.object(axtree, 'Converter'), mock.patch.object(frame_tree, 'splice', return_value={'nodes': []}):
            c._read_frame('s', {'nodes': []}, cost)
        self.assertEqual(cost['unheard'], 'ValueError: no')


class TheVerb(unittest.TestCase):
    def verb(self, role, tag, listens, attrs={}, **props):
        return axtree.Converter.action_verb(role, {'tag': tag, 'clickable': listens}, attrs, None, props)

    def test_a_disabled_node_is_never_clickable(self):
        for role, tag, attrs in (('genericContainer', 'div', {}), ('genericContainer', 'input', {'type': 'date'}), ('genericContainer', 'textarea', {})):
            self.assertEqual(self.verb(role, tag, True, attrs, disabled=True), 'clickAncestor', tag)
            self.assertEqual(self.verb(role, tag, True, attrs), 'click', tag)

    def test_a_native_element_with_a_role_of_its_own_is_clickable_when_the_page_listens(self):
        """A range is a slider and an <a> with no href may have any role: neither is a clickable role natively, so Chromium says `click` for the listener alone."""
        for role, tag, attrs in (('slider', 'input', {'type': 'range'}), ('image', 'a', {})):
            self.assertEqual(self.verb(role, tag, True, attrs), 'click', role)
            self.assertEqual(self.verb(role, tag, False, attrs), 'clickAncestor', role)


class TheQuestionAsked(unittest.TestCase):
    """LISTENERS_JS as a browser runs it, over stand-ins for the document and the console's `getEventListeners`."""
    def test_it_asks_the_native_controls_the_plug_ins_and_what_is_editable(self):
        script = """const make = (localName, on = {}, isContentEditable = false, more = {}) => ({localName, on, isContentEditable, parentElement: null, hasAttribute: () => false, ...more});
const editor = make('div', {}, true), svg = make('svg', {click: [1]}, false, {isContentEditable: undefined, parentElement: editor});      // only an HTML element has `isContentEditable`
const path = make('path', {}, false, {isContentEditable: undefined, parentElement: svg}), marked = make('svg', {click: [1]}, false, {isContentEditable: undefined, hasAttribute: name => name === 'contenteditable'});
const all = [make('html'), make('a', {click: [1]}), make('object'), make('embed', {mousedown: [1]}), make('div', {click: [1]}), make('p', {}, true), make('input', {keydown: [1]}), make('label', {DOMActivate: [1]}), make('button', {mouseup: [1]}), editor, svg, path, marked];
globalThis.document = {querySelectorAll: () => all}; globalThis.getEventListeners = element => element.on;
console.log(eval(""" + json.dumps(page_raw.LISTENERS_JS) + '));'
        told = json.loads(subprocess.run(['node', '-e', script], capture_output=True, text=True, check=True).stdout)
        self.assertEqual(told, {'count': 13, 'asked': [[1, 1], [2, 0], [3, 1], [5, 0], [6, 0], [7, 1], [8, 1], [9, 0], [10, 1], [11, 0], [12, 1]]})


if __name__ == '__main__':
    unittest.main()
