"""A11-1190: a tree is of a loaded document only where the document had loaded before the tree was asked for. A whole read asks the trees and then the page's state in one round trip, and the page runs on between them: a
`load` that ended in the meantime had trees without its listeners marked as loaded, and `keep_read_actions` then kept their missing `clickable` as what NVDA's buffer read. Made pages only (ADR 0047)."""
import json, pathlib, sys, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import axtree, incremental, page_raw
from test_a11_883_clickable import clicks
from test_incremental import Browser, load
from predictor.read_again import is_loading


def page(listening, ready_before, ready_after):
    """A `call_many` of a page with one box of text in it: `listening` says whether the box has a click listener when the trees are read, `ready_before` and `ready_after` what `document.readyState` is ahead of the trees and behind them."""
    strings = ['#document', 'DIV', '#text', 'words']
    nodes = {'nodeType': [9, 1, 3], 'nodeName': [0, 1, 2], 'nodeValue': [-1, -1, 3], 'parentIndex': [-1, 0, 1], 'backendNodeId': [1, 2, 3], 'attributes': [[], [], []], 'isClickable': {'index': [1] if listening else []}}
    snapshot = {'strings': strings, 'documents': [{'baseURL': -1, 'nodes': nodes, 'layout': {'nodeIndex': [], 'text': [], 'styles': [], 'bounds': []}}]}
    value = lambda string: {'type': 'string', 'value': string}
    tree = [{'nodeId': '1', 'role': {'type': 'internalRole', 'value': 'RootWebArea'}, 'chromeRole': {'type': 'internalRole', 'value': 144}, 'backendDOMNodeId': 1, 'childIds': ['2']},
            {'nodeId': '2', 'parentId': '1', 'role': value('generic'), 'backendDOMNodeId': 2, 'childIds': ['3']},
            {'nodeId': '3', 'parentId': '2', 'role': value('StaticText'), 'name': value('words'), 'backendDOMNodeId': 3, 'childIds': []}]
    state = {'url': 'http://x/', 'title': 't', 'readyState': ready_after, 'lang': 'en', 'caret': None}
    def answer(method, params):
        if method == 'Accessibility.getFullAXTree': return {'nodes': tree}
        if method == 'DOMSnapshot.captureSnapshot': return snapshot
        if method == 'Page.getFrameTree': return {'frameTree': {'frame': {'id': 'main'}}}
        if method == 'Page.getLayoutMetrics': return {}
        if params['expression'] == 'document.readyState': return {'result': {} if ready_before is None else {'value': ready_before}}
        if params['expression'] == page_raw.LISTENERS_JS: return {'result': {'value': json.dumps({'count': 1, 'asked': []})}}
        return {'result': {'value': json.dumps(state)}}
    return lambda commands: [answer(method, params) for method, params in commands]


def read(listening=False, ready_before='complete', ready_after='complete'):
    snap = axtree.Converter().convert(page_raw.fetch(page(listening, ready_before, ready_after)))
    return {**snap, 'viewport': {'pageY': 0, 'clientHeight': 900}}


class ALoadThatEndsWhileTheTreeIsRead(unittest.TestCase):
    def test_the_document_is_asked_whether_it_has_loaded_before_its_trees_are(self):
        sent = []
        answer = page(False, 'complete', 'complete')
        page_raw.fetch(lambda commands: sent.extend(commands) or answer(commands))
        self.assertEqual(sent[0][1]['expression'], 'document.readyState')

    def test_a_tree_asked_for_while_the_document_loaded_is_of_a_loading_page(self):
        for ready in ('loading', 'interactive'):
            self.assertTrue(is_loading(read(ready_before=ready)), ready)

    def test_a_tree_asked_for_once_it_had_loaded_is_of_the_loaded_page(self):
        self.assertFalse(is_loading(read()))

    def test_a_document_opened_again_behind_the_trees_is_still_loading(self):
        self.assertTrue(is_loading(read(ready_after='loading')))

    def test_where_the_question_ahead_has_no_answer_the_state_stands(self):
        self.assertFalse(is_loading(read(ready_before=None)))
        self.assertTrue(is_loading(read(ready_before=None, ready_after='loading')))

    def test_a_listener_the_load_adds_is_said_though_the_load_ends_while_the_tree_before_it_is_read(self):
        self.assertEqual(clicks(read(ready_before='interactive'), read(listening=True)), {read()['nodes'][1]['uid']})

    def test_a_listener_added_after_the_loaded_page_was_read_is_not_said(self):
        self.assertEqual(clicks(read(), read(listening=True)), set())


class TheTreesHeldFromALoadingPage(unittest.TestCase):
    def reads(self, *ready_states):
        """How each read of one page was made and whether its tree says it is loaded, with `document.readyState` as given at each. Nothing else of the page changes, as when a load only adds listeners."""
        raw = load(); browser = Browser(raw); reader = incremental.Reader(); made = []
        for ready in ready_states:
            browser.raw['page'] = dict(browser.raw['page'], readyState=ready)
            tree = reader.read(browser.call_many, browser.context_of)
            made.append((reader.cost['reason'], tree['nodes'][0]['docLoaded']))
        return made

    def test_they_are_read_again_once_the_document_has_loaded(self):
        self.assertEqual(self.reads('interactive', 'interactive', 'complete', 'complete')[2:], [('loaded', True), (None, True)])

    def test_they_are_brought_up_to_date_while_it_still_loads(self):
        self.assertEqual(self.reads('interactive', 'interactive', 'interactive')[2], (None, False))

    def test_reading_them_again_does_not_count_as_the_page_changing_all_the_time(self):
        browser = Browser(load()); reader = incremental.Reader()
        for ready in ('interactive', 'interactive', 'complete'):
            browser.raw['page'] = dict(browser.raw['page'], readyState=ready)
            reader.read(browser.call_many, browser.context_of)
        self.assertEqual((reader.cost['reason'], reader.futile), ('loaded', 0))

    def test_a_loading_page_read_from_scratch_by_the_check_is_still_of_a_loading_page(self):
        browser = Browser(load()); reader = incremental.Reader(verify=True)
        def read(ready):
            browser.raw['page'] = dict(browser.raw['page'], readyState=ready)
            reader.read(browser.call_many, browser.context_of)
        read('interactive'); read('interactive')
        link = next(n['backendDOMNodeId'] for n in browser.ax.values() if n.get('role', {}).get('value') == 'link' and not n.get('ignored'))
        box = next(n for n in browser.ax.values() if n.get('role', {}).get('value') == 'checkbox')      # changed with nothing to say so: the check differs and keeps what it read from scratch
        for p in box['properties']:
            if p['name'] == 'checked': p['value'] = {'type': 'tristate', 'value': 'true' if p['value']['value'] != 'true' else 'false'}
        browser.focus(link)
        read('interactive')
        self.assertEqual(reader.cost['verified'], 'differs')
        read('complete')
        self.assertEqual(reader.cost['reason'], 'loaded')

    def test_those_of_a_loaded_page_are_brought_up_to_date(self):
        self.assertEqual(self.reads('complete', 'complete', 'complete')[2], (None, True))


if __name__ == '__main__':
    unittest.main()
