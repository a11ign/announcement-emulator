"""A11-956: a field whose page removes its placeholder as it takes the focus is not told with that placeholder (18515).

A test types into the field a few milliseconds after the focus, so the trees that show the focus are read after the key, and a tree read before the focus still has the placeholder. The page's note of the field at
the focus says it is gone (predictor/control_note.py, test_a11_1110_typed.py). The words of the whole predictor over a recording of hand-made trees."""
import json, os, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import axtree, page_dom, node_facts
from test_replay import HAVE, replay_file

FIELD = 7      # the field's DOM node, as the browser numbers it
NAME = 'Email Address'


def converted(seq, t, ms, value=''):
    """A tree of a page with the labelled field alone, as the runtime's converter makes it of what the DevTools port answers."""
    strings = []
    def s(text):
        if text not in strings: strings.append(text)
        return strings.index(text)
    def role(name): return {'value': next(number for number, chrome in node_facts.ROLES.items() if chrome == name)}
    attributes = [s('id'), s('email'), s('type'), s('email'), s('placeholder'), s(NAME)]
    elements = {'backendNodeId': [1, FIELD], 'parentIndex': [-1, 0], 'nodeName': [s('#document'), s('INPUT')], 'nodeType': [9, 1], 'attributes': [[], attributes]}
    dom = {'strings': strings, 'documents': [{'nodes': elements, 'layout': {'nodeIndex': [], 'text': [], 'styles': [], 'bounds': []}, 'baseURL': s('http://shop.example/')}]}
    label = {'type': 'relatedElement', 'nativeSource': 'labelfor', 'value': {'value': NAME}}
    ax = [{'nodeId': '1', 'chromeRole': role('rootWebArea'), 'name': {'value': 'Shop'}, 'childIds': ['2'], 'backendDOMNodeId': 1},
          {'nodeId': '2', 'parentId': '1', 'chromeRole': role('textField'), 'name': {'value': NAME, 'sources': [label]}, 'value': {'value': value}, 'childIds': [], 'backendDOMNodeId': FIELD,
           'properties': [{'name': 'focusable', 'value': {'value': True}}, {'name': 'editable', 'value': {'value': 'plaintext'}}]}]
    raw = {'ax': ax, '_dom': page_dom.Dom(dom), 'page': {'url': 'http://shop.example/', 'title': 'Shop', 'readyState': 'complete', 'lang': 'en'}, 'viewport': {}, 'frames': {}}
    return dict(axtree.Converter().convert(raw), seq=seq, t=t, ms=ms, page=1)


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class TheWords(unittest.TestCase):
    def said(self, placeholder_at_focus):
        """What NVDA+Tab says of the move, for a recording: a tree, the focus, the first key, and a tree read across the typing."""
        before, late = converted(0, 1000, 50), converted(1, 1100, 300, value='a@b.example')
        control = {'value': '', 'placeholder': NAME if placeholder_at_focus else ''}
        focus = {'e': 'focusin', 'page': 1, 't': 1120, 'tag': 'input', 'id': 'email', 'names': [NAME], 'backendNodeId': FIELD, 'axName': NAME, 'axRole': 'textField',
                 'control': control}
        key = {'e': 'keydown', 'page': 1, 't': 1160, 'key': 'a', 'at': {'editable': True}}
        rows = [{'k': 'snap', 'arrived': 1.06, 'body': before}, {'k': 'page', 'arrived': 1.17, 'body': key}, {'k': 'page', 'arrived': 1.18, 'body': focus}, {'k': 'snap', 'arrived': 1.5, 'body': late}]
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, 'recording.jsonl')
            with open(path, 'w', encoding='utf-8') as f: f.writelines(json.dumps(row) + '\n' for row in rows)
            records = replay_file(path, '--no-sweeps', '--report-focus')['records']
        return [r['repeatFocus'] for r in records if r['kind'] == 'speech' and r['cause'] == 'focus']

    def test_a_field_whose_page_took_the_placeholder_away_says_its_name_once(self):
        self.assertEqual(self.said(placeholder_at_focus=False), [f'{NAME}, edit, focused, blank'])

    def test_one_whose_placeholder_stays_says_it_after_the_name_as_NVDA_does(self):
        self.assertEqual(self.said(placeholder_at_focus=True), [f'{NAME}, edit, focused, {NAME}, blank'])


if __name__ == '__main__': unittest.main()
