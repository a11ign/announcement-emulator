"""A11-971: a tab with no `aria-selected` is selected while it has the focus (18139), as Chromium has it (`AXNodeObject::IsSelected`).

The tree of the move is read after the test's next Tab, so it calls the tab not selected. The converter marks the tabs the browser would select, and predictor/as_at_focus.py selects the marked one at the focus."""
import json, os, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import axtree, page_dom, node_facts, focus_tree
from predictor import as_at_focus
from test_replay import HAVE, replay_file

UNSELECTED = {}


def converted(*tabs, list_properties=(), partial=False):
    """The converted tree of a tab list whose tabs have the DOM attributes given, one dict for each."""
    strings = []
    def s(text):
        if text not in strings: strings.append(text)
        return strings.index(text)
    def role(name): return {'value': next(number for number, chrome in node_facts.ROLES.items() if chrome == name)}
    flat = lambda attrs: [s(part) for pair in {'role': 'tab', **attrs}.items() for part in pair]
    ids = list(range(3, 3 + len(tabs)))
    elements = {'backendNodeId': [1, 2, *ids], 'parentIndex': [-1, 0, *[1] * len(tabs)], 'nodeName': [s('#document'), s('UL'), *[s('A')] * len(tabs)], 'nodeType': [9, 1, *[1] * len(tabs)],
                'attributes': [[], [s('role'), s('tablist')], *map(flat, tabs)]}
    dom = {'strings': strings, 'documents': [{'nodes': elements, 'layout': {'nodeIndex': [], 'text': [], 'styles': [], 'bounds': []}, 'baseURL': s('http://shop.example/')}]}
    ax = [{'nodeId': '1', 'chromeRole': role('rootWebArea'), 'name': {'value': 'Shop'}, 'childIds': ['2'], 'backendDOMNodeId': 1},
          {'nodeId': '2', 'parentId': '1', 'chromeRole': role('tabList'), 'childIds': [str(i) for i in ids], 'backendDOMNodeId': 2, 'properties': list(list_properties)},
          *[{'nodeId': str(i), 'parentId': '2', 'chromeRole': role('tab'), 'name': {'value': f'Tab {i}'}, 'childIds': [], 'backendDOMNodeId': i, 'properties': [{'name': 'selected', 'value': {'value': False}}]} for i in ids]]
    raw = {'ax': ax, '_dom': page_dom.Dom(dom), 'page': {'url': 'http://shop.example/', 'title': 'Shop', 'readyState': 'complete', 'lang': 'en'}, 'viewport': {}, 'frames': {}}
    raw['_dom'].partial = partial
    return axtree.Converter().convert(raw)


def selected_at_the_focus(snap):
    """`selected` of each tab in the tree the move onto the first one is told from."""
    first = next(n for n in snap['nodes'] if n['role'] == 'tab')
    return [n['selected'] for n in as_at_focus.with_tab_selected(snap, first['uid'])['nodes'] if n['role'] == 'tab']


class ATabTheFocusSelects(unittest.TestCase):
    def test_it_is_selected_at_the_focus_and_the_others_are_not(self):
        snap = converted(UNSELECTED, UNSELECTED)
        self.assertEqual(selected_at_the_focus(snap), [True, False])
        self.assertEqual([n['selected'] for n in snap['nodes'] if n['role'] == 'tab'], [False, False], 'the tree given is not changed')


class ATabTheFocusLeavesAlone(unittest.TestCase):
    def test_a_focus_tree_is_a_part(self): self.assertTrue(focus_tree.Described.partial)

    def test_in_a_part_of_a_tree_which_may_not_hold_the_tab_that_says(self): self.assertEqual(selected_at_the_focus(converted(UNSELECTED, partial=True)), [False])

    def test_where_it_says_false(self): self.assertEqual(selected_at_the_focus(converted({'aria-selected': 'false'}, UNSELECTED)), [False, False])

    def test_where_another_tab_of_the_list_says_whether_it_is_selected(self): self.assertEqual(selected_at_the_focus(converted(UNSELECTED, {'aria-selected': 'true'})), [False, False])

    def test_where_another_tab_of_the_list_opens_something(self):
        """18139's Guest Rewards, in a list with the language menu: NVDA does not call it selected."""
        self.assertEqual(selected_at_the_focus(converted(UNSELECTED, {'aria-expanded': 'false'})), [False, False])

    def test_where_the_list_takes_more_than_one(self):
        self.assertEqual(selected_at_the_focus(converted(UNSELECTED, UNSELECTED, list_properties=[{'name': 'multiselectable', 'value': {'value': True}}])), [False, False])


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class TheWords(unittest.TestCase):
    def said(self, *tabs):
        """What NVDA says of the move onto the first tab, for a recording whose only tree of the focus is read after the focus moved on: the tab has no focus in it."""
        before, after = (dict(converted(*tabs), seq=seq, t=t, ms=20, page=1) for seq, t in ((0, 1000), (1, 1400)))
        focus = {'e': 'focusin', 'page': 1, 't': 1100, 'tag': 'a', 'id': None, 'role': 'tab', 'names': ['Tab 3'], 'backendNodeId': 3, 'axName': 'Tab 3', 'axRole': 'tab'}
        rows = [{'k': 'snap', 'arrived': 1.02, 'body': before}, {'k': 'page', 'arrived': 1.11, 'body': focus}, {'k': 'snap', 'arrived': 1.42, 'body': after}]
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'recording.jsonl')
            with open(path, 'w', encoding='utf-8') as f: f.writelines(json.dumps(row) + '\n' for row in rows)
            records = replay_file(path, '--no-sweeps', '--report-focus')['records']
        return [r['repeatFocus'] for r in records if r['kind'] == 'speech' and r['cause'] == 'focus']

    def test_the_tab_the_focus_selects_is_said_selected(self):
        self.assertIn('selected', self.said(UNSELECTED, UNSELECTED)[0])

    def test_the_one_in_a_list_that_opens_something_is_not(self):
        self.assertNotIn('selected', self.said(UNSELECTED, {'aria-expanded': 'false'})[0])


if __name__ == '__main__': unittest.main()
