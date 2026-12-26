"""A11-956: a field whose page removes its placeholder as it takes the focus is not told with that placeholder (18515).

A test types into the field a few milliseconds after the focus, so the move is told from a tree read before the key (A11-791), and here that is a tree read before the focus, which still has the placeholder. The browser's
part of the tree at the move (`focusTree`) is what says it is gone. Pure tests of predictor/as_at_focus.py `before_typing` on small trees, and the words of the whole predictor over a recording of hand-made trees."""
import copy, json, os, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import axtree, page_dom, node_facts
from predictor import as_at_focus
from test_replay import HAVE, replay_file

FIELD = 7      # the field's DOM node, as the browser numbers it
NAME = 'Email Address'


def field(**more):
    return {'ix': 1, 'uid': 'f', 'backendId': FIELD, 'htmlTag': 'input', 'role': 'editableText', 'name': NAME, 'nameFrom': 'relatedElement', 'value': '', 'placeholder': NAME, 'state': {'focusable': True}, **more}


def tree(t, ms, **node):
    return {'t': t, 'ms': ms, 'nodes': [{'ix': 0, 'uid': 'root', 'role': 'document', 'name': '', 'state': {}}, field(**node)], 'focusIx': -1}


def at_focus(**more):
    """The field as the browser's part of its tree has it at the focus: no placeholder, unless one is given."""
    node = dict(field(**more))
    if 'placeholder' not in more: del node['placeholder']
    return {'ancestors': [], 'nodes': [node]}


def told(focus_tree, **before_node):
    """(the earlier tree, the tree and node that `before_typing` answers with) of a move whose newest tree was read across the typing."""
    before, late = tree(900, 90, **before_node), tree(1000, 300, value='a@b', placeholder='')
    event = {'e': 'focusin', 't': 1000, 'backendNodeId': FIELD, 'tag': 'input', **({'focusTree': focus_tree} if focus_tree is not None else {})}
    return before, as_at_focus.before_typing([before, late], late, late['nodes'][1], event, 1040)


class APlaceholderTakenAwayAtTheFocus(unittest.TestCase):
    def test_it_is_not_told_and_the_rest_comes_from_the_earlier_tree(self):
        _, (snap, node) = told(at_focus(name='Another'))
        self.assertNotIn('placeholder', node)
        self.assertEqual((node['name'], node['value'], snap['t']), (NAME, '', 900))
        self.assertIs(snap['nodes'][1], node)

    def test_one_that_is_now_empty_is_gone_too(self):
        self.assertNotIn('placeholder', told(at_focus(placeholder=''))[1][1])

    def test_the_earlier_tree_is_not_changed(self):
        before, _ = told(at_focus())
        self.assertEqual(before, tree(900, 90))


class LeftAsItWas(unittest.TestCase):
    def kept(self, focus_tree, **before_node):
        before, (snap, node) = told(focus_tree, **before_node)
        self.assertIs(snap, before)
        self.assertEqual(node['placeholder'], NAME)

    def test_with_no_focus_tree_on_the_event(self): self.kept(None)
    def test_where_the_focus_tree_does_not_hold_the_element(self): self.kept(at_focus(backendId=FIELD + 1))
    def test_where_its_attributes_were_not_read(self): self.kept({'ancestors': [], 'nodes': [{k: v for k, v in at_focus()['nodes'][0].items() if k != 'htmlTag'}]})
    def test_where_it_holds_a_value_it_was_read_after_typing_began(self): self.kept(at_focus(value='a'))
    def test_where_it_still_has_a_placeholder(self): self.kept(at_focus(placeholder=NAME))
    def test_a_field_named_by_its_placeholder(self): self.kept(at_focus(), nameFrom='placeholder')

    def test_a_move_told_from_the_newest_tree(self):
        newest = tree(900, 90)
        event = {'e': 'focusin', 't': 1000, 'backendNodeId': FIELD, 'focusTree': at_focus()}
        self.assertIs(as_at_focus.before_typing([newest], newest, newest['nodes'][1], event, 1040)[1], newest['nodes'][1])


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
        node = copy.deepcopy(next(n for n in before['nodes'] if n.get('backendId') == FIELD))
        if not placeholder_at_focus: del node['placeholder']
        focus = {'e': 'focusin', 'page': 1, 't': 1120, 'tag': 'input', 'id': 'email', 'names': [NAME], 'backendNodeId': FIELD, 'axName': NAME, 'axRole': 'textField',
                 'focusTree': {'ancestors': [1], 'nodes': [dict(node, ix=0, depth=0)]}}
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
