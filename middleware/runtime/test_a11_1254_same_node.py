"""A11-1254: a node has the same ID for NVDA in every read of the tree.

NVDA knows a container it has said by its unique ID (`speech/speech.py` `getTextInfoSpeech`, `getControlFieldSpeech` #2199). Chromium keeps that ID for a node. Foresay gave the node's index in the tree, which moves when a node is added
above it: `main landmark` was said again at a stop inside the same `main`, at whichever stop came after the tree with the new node. Run through NVDA's source where it is installed, over trees made here."""
import json, os, pathlib, subprocess, sys, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_aria_hidden import HAVE, PYTHON, DOWNLOADS
from test_a11_1084_walk_start import control_home
from test_a11_797_tab_from_the_caret import focusin, node as node_797, page, run, stops, tab, text

HERE = os.path.dirname(os.path.abspath(__file__))

SCRIPT = """import json, sys
sys.path.insert(0, '.')
from predictor import nvda as predictor_nvda
nvda = predictor_nvda.boot_nvda()
driver = nvda.driver
import standin

def node(uid, role, name='', *kids, **more):
    return dict(uid=uid, role=role, name=name, nameFrom=more.pop('nameFrom', 'contents'), state=more.pop('state', {}), kids=list(kids), **more)

def link(uid, name, focused=False):
    return node(uid, 'link', name, node(uid + 50, 'staticText', name), state=dict({'focusable': True, 'linked': True}, **({'focused': True} if focused else {})), htmlTag='a', url='http://x/' + name, defaultActionVerb='jump')

def flat(root, uids=True):
    out = []
    def walk(n, depth):
        ix = len(out); made = {k: v for k, v in n.items() if k != 'kids' and (uids or k != 'uid')}; out.append(made)
        made.update(ix=ix, depth=depth, childrenIx=[walk(k, depth + 1) for k in n['kids']])
        return ix
    walk(root, 0)
    at = {n.get('uid'): n['ix'] for n in out}
    for n in out:
        for key in [k for k in n if k.endswith('Of') or k.endswith('By') or k.endswith('To')]:      # relations are written here by uid, and listed by index as a tree lists them
            n[{'labelledBy': 'labelledByIx', 'errorTo': 'errorMessageIx', 'headedBy': 'tableCellColumnHeadersIx'}[key]] = [at[u] for u in n.pop(key)]
    focus = next((n['ix'] for n in out if n['state'].get('focused')), -1)
    return dict(nodes=out, focusIx=focus, sel=None, t=0, url='http://x/')

def page(focus, added=False, uids=True, second='main'):
    before = [node(900, 'paragraph', '', node(901, 'staticText', 'New'))] if added else []
    return flat(node(0, 'rootWebArea', 'A page', *before,
        node(1, 'main', '', link(2, 'One', focus == 'One'), link(3, 'Two', focus == 'Two')),
        node(4, second, '', link(5, 'Three', focus == 'Three'), nameFrom='attribute')), uids)

class Session(predictor_nvda.SnapshotSession):
    def __init__(self, snap): super().__init__(snap); self.acted = []
    def action(self, ix, *a, **k): self.acted.append(self.snap['nodes'][ix]['uid'])

def said(act):
    i = len(driver.SPY.sequences); act(); driver._flush(); return driver.SPY.text_since(i)

def start(snap):
    session = Session(snap); doc = nvda.live.LiveDoc(session=session)
    return session, doc

def tab(session, doc, snap):
    session.snap = snap; return said(lambda: doc.settle(moves_focus=True))

def later(session, doc, snap):
    session.snap = snap; return said(lambda: doc.settle(acted=True, stayed=True))

def walk(*steps):
    session, doc = start(steps[0][1])
    return [(tab if kind == 'tab' else later)(session, doc, snap) for kind, snap in steps]

def form(added=False):
    before = [node(900, 'paragraph', '', node(901, 'staticText', 'New'))] if added else []
    return flat(node(0, 'rootWebArea', 'A page', *before,
        node(1, 'group', 'Delivery', node(2, 'staticText', 'Delivery'),
             node(3, 'textField', 'Post code', state={'focusable': True, 'focused': True, 'editable': True}, htmlTag='input', invalidState='true', errorTo=[7], nameFrom='attribute'),
             nameFrom='relatedElement', labelledBy=[2]),
        node(7, 'paragraph', '', node(8, 'staticText', 'Enter a post code')),
        node(20, 'table', '', node(21, 'row', '', node(22, 'columnHeader', 'Price', node(23, 'staticText', 'Price'), tableCellRowIndex=0, tableCellColumnIndex=0)),
             node(24, 'row', '', node(25, 'cell', 'Buy', link(26, 'Buy'), tableCellRowIndex=1, tableCellColumnIndex=0, headedBy=[22])), tableRowCount=2, tableColumnCount=1)))

def with_focus(snap, uid):
    nodes = [dict(n, state=dict({k: v for k, v in n['state'].items() if k != 'focused'}, **({'focused': True} if n['uid'] == uid else {}))) for n in snap['nodes']]
    return dict(snap, nodes=nodes, focusIx=next(n['ix'] for n in nodes if n['uid'] == uid))

def activated(added):
    session, doc = start(with_focus(form(), 26))
    tab(session, doc, with_focus(form(), 26))
    later(session, doc, with_focus(form(added), 26))
    said(lambda: doc.press('enter'))
    return session.acted

def field(uid, value):
    return flat(node(0, 'rootWebArea', 'A page', node(uid, 'textField', 'Post code', state={'focusable': True, 'focused': True, 'editable': True}, htmlTag='input', value=value)))

def value_after_repoint(uid):
    # the focused field is read again, as after a key in focus mode: either the same node, or one the page built anew where it was
    session, doc = start(field(2, 'old'))
    tab(session, doc, field(2, 'old'))
    obj = nvda.live.globalVars.focusObject
    session.snap = field(uid, 'new'); doc.refresh(); doc.repoint(obj)
    return obj.IAccessibleObject.accValue(0)

def ids(snap):
    out = []
    def take(pn):
        out.append(pn.unique_id)
        for k in pn.kids: take(k)
    take(standin.build_platform_tree(snap['nodes']))
    return out

def prices(focus, added=False):
    before = [node(900, 'paragraph', '', node(901, 'staticText', 'New'))] if added else []
    def cell(uid, column, kid): return node(uid, 'cell', kid['name'], kid, tableCellRowIndex=1, tableCellColumnIndex=column)
    def head(uid, column, name): return node(uid, 'columnHeader', name, node(uid + 1, 'staticText', name), tableCellRowIndex=0, tableCellColumnIndex=column)
    return flat(node(0, 'rootWebArea', 'A page', *before, node(1, 'table', '',
        node(2, 'row', '', head(10, 0, 'Buy it'), head(12, 1, 'Rent it')),
        node(3, 'row', '', cell(20, 0, link(30, 'Buy', focus == 'Buy')), cell(21, 1, link(31, 'Rent', focus == 'Rent'))), tableRowCount=2, tableColumnCount=2)))

def titled(added):
    before = [node(900, 'paragraph', '', node(901, 'staticText', 'New'))] if added else []
    return flat(node(0, 'rootWebArea', 'A page', *before,
        node(1, 'group', 'Delivery', node(2, 'heading', 'Delivery', node(9, 'staticText', 'Delivery'), hierarchicalLevel=2), nameFrom='relatedElement', labelledBy=[2])))

def group_name_is_in_its_content(added):
    nodes = titled(added)['nodes']
    builder = standin.Builder(standin.build_platform_tree(nodes)); builder.build()
    return builder._field_of(next(n['ix'] for n in nodes if n['uid'] == 1)).attrs.get('labelledByContent')

def table_ids_of_a_cell_in_a_cell():
    # the walk carries the table down to its cells only: a cell inside a cell looks its table up
    def cell(uid, *kids): return node(uid, 'cell', 'Buy', *kids, tableCellRowIndex=0, tableCellColumnIndex=0)
    nodes = flat(node(0, 'rootWebArea', 'A page', node(900, 'paragraph', '', node(901, 'staticText', 'New')),
        node(1, 'table', '', node(2, 'row', '', cell(3, cell(4, node(5, 'staticText', 'Buy')))), tableRowCount=1, tableColumnCount=1)))['nodes']
    builder = standin.Builder(standin.build_platform_tree(nodes)); builder.build()
    return [builder._field_of(next(n['ix'] for n in nodes if n['uid'] == uid)).attrs.get('table-id') for uid in (3, 4)]

def node_asked_for(uid):
    # what NVDA asks Windows for by a unique ID, answered from a tree whose indexes are not those of the first read
    session, doc = start(form(True))
    wanted = next(n for n in doc.world.by_ix.values() if n.uid == uid)
    import IAccessibleHandler
    got = IAccessibleHandler.accessibleObjectFromEvent(nvda.live.HWND, -4, wanted.unique_id)
    return got and got[0].pn.uid

def same_element_across_reads(uid):
    import objlayer
    first, second = (objlayer.World(standin.build_platform_tree(form(added)['nodes'])) for added in (False, True))
    of = lambda world: world.facade(next(n for n in world.by_ix.values() if n.uid == uid))
    return [of(first) == of(second), hash(of(first)) == hash(of(second))]

framed = 1 << 40
def twins(uid_of_second):
    return flat(node(0, 'rootWebArea', 'A page', node(framed + 1, 'paragraph', '', node(framed + 2, 'staticText', 'In a frame')),
                     node(5, 'paragraph', '', node(6, 'staticText', 'First')), node(uid_of_second, 'paragraph', '', node(7, 'staticText', 'Second'))))

def buffer_text(snap):
    session, doc = start(snap)
    return nvda.live.L.buffers[doc.b._h].all_text()

one, two = page('One'), page('Two', added=True)
print(json.dumps({
    'added': walk(('tab', one), ('tab', two)),
    'treeBeforeTheMove': walk(('tab', one), ('later', page('One', added=True)), ('tab', two)),
    'treeAfterTheMove': walk(('tab', one), ('tab', page('Two')), ('later', two)),
    'otherMain': walk(('tab', one), ('tab', page('Three', added=True))),
    'otherRegion': walk(('tab', one), ('tab', page('Three', added=True, second='navigation'))),
    'noUids': walk(('tab', page('One', uids=False)), ('tab', page('Two', uids=False))),
    'form': walk(('tab', form()), ('later', form(True))),
    'formAtOnce': walk(('tab', form(True))),
    'cell': walk(('tab', with_focus(form(), 3)), ('later', with_focus(form(True), 3)), ('tab', with_focus(form(True), 26))),
    'cellUnmoved': walk(('tab', with_focus(form(), 3)), ('tab', with_focus(form(), 26))),
    'sameRow': walk(('tab', prices('Buy')), ('tab', prices('Rent'))),
    'sameRowMoved': walk(('tab', prices('Buy')), ('tab', prices('Rent', added=True))),
    'labelled': [group_name_is_in_its_content(False), group_name_is_in_its_content(True)],
    'askedFor': node_asked_for(26),
    'nestedCell': table_ids_of_a_cell_in_a_cell(),
    'sameElement': same_element_across_reads(26),
    'activated': activated(False),
    'activatedMoved': activated(True),
    'repointed': [value_after_repoint(2), value_after_repoint(9)],
    'ids': ids(twins(5)),
    'idsAgain': ids(twins(5)),
    'idsNoUids': ids(page('One', uids=False)),
    'twinText': buffer_text(twins(5)),
}))"""


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class SameNode(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        out = subprocess.run([str(PYTHON), '-I', '-c', SCRIPT], cwd=HERE, capture_output=True, text=True, timeout=300, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
        assert out.returncode == 0, out.stderr[-3000:]
        cls.said = json.loads(out.stdout.splitlines()[-1])

    def test_a_node_added_above_a_landmark_does_not_have_it_said_again(self):
        first, second = self.said['added']
        self.assertIn('main landmark', first)
        self.assertIn('Two', second)
        self.assertNotIn('main landmark', second)

    def test_the_words_are_the_same_whether_the_tree_comes_before_the_move_or_after(self):
        words = lambda run: [line for step in self.said[run] for line in step.split('\n') if line]
        self.assertEqual(words('treeBeforeTheMove'), words('treeAfterTheMove'))

    def test_another_landmark_is_said(self):
        self.assertIn('main landmark', self.said['otherMain'][1])
        self.assertIn('navigation landmark', self.said['otherRegion'][1])

    def test_a_tree_with_no_ids_keeps_the_index(self):
        self.assertNotIn('main landmark', self.said['noUids'][1])
        self.assertEqual(self.said['idsNoUids'], list(range(len(self.said['idsNoUids']))))

    def test_a_group_named_by_its_own_text_and_an_error_message_are_said_where_the_indexes_moved(self):
        stop, after = self.said['form']
        self.assertEqual(stop, self.said['formAtOnce'][0])
        self.assertEqual(stop.count('Delivery'), 1)
        self.assertIn('Enter a post code', stop)
        self.assertEqual(after, '')

    def test_a_cell_says_its_column_header_where_the_indexes_moved(self):
        self.assertIn('Price', self.said['cellUnmoved'][1])
        self.assertEqual(self.said['cell'][2], self.said['cellUnmoved'][1])

    def test_a_table_is_the_same_table_where_the_indexes_moved(self):
        self.assertIn('column 2', self.said['sameRow'][1])
        self.assertEqual(self.said['sameRowMoved'][1], self.said['sameRow'][1])

    def test_a_cell_in_a_cell_is_in_the_same_table(self):
        outer, inner = self.said['nestedCell']
        self.assertEqual(inner, outer)

    def test_a_group_s_label_is_known_as_its_own_text_where_the_indexes_moved(self):
        self.assertEqual(self.said['labelled'], ['true', 'true'])

    def test_the_node_asked_for_by_its_id_is_that_node_and_equal_in_every_read(self):
        self.assertEqual(self.said['askedFor'], 26)
        self.assertEqual(self.said['sameElement'], [True, True])

    def test_enter_asks_the_browser_for_the_node_the_caret_is_on_where_the_indexes_moved(self):
        self.assertEqual(self.said['activated'], [26])
        self.assertEqual(self.said['activatedMoved'], [26])

    def test_the_focused_object_follows_its_node_and_one_built_anew_in_its_place(self):
        self.assertEqual(self.said['repointed'], ['new', 'new'])

    def test_an_id_is_never_zero_fits_a_c_int_and_is_one_node_s_alone(self):
        ids = self.said['ids']
        self.assertEqual(ids, self.said['idsAgain'])
        self.assertEqual(len(set(ids)), len(ids))
        self.assertTrue(all(i != 0 and -2 ** 31 <= i < 2 ** 31 for i in ids), ids)
        self.assertEqual(ids[0], 1)

    def test_a_second_node_of_one_uid_is_still_in_the_buffer(self):
        for words in ('In a frame', 'First', 'Second'): self.assertIn(words, self.said['twinText'])


def wrapped(t, wrapper=True):
    """A link under a container with a click listener, as a page puts one round its content once its script has run; `wrapper=False` is the page before that."""
    link_of = lambda ix: node_797(ix, 'link', 'Tides', focusable=True, uid=300)
    if not wrapper: return page(text(1, 'Harbour'), link_of(2), t=t)
    tree = page(node_797(1, 'genericContainer', '', kids=[2, 3], defaultActionVerb='click', uid=200), text(2, 'Harbour'), link_of(3), t=t)
    tree['nodes'][0]['childrenIx'] = [1]
    for n in tree['nodes'][2:]: n['depth'] = 2
    return tree


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class WhatControlHomeSaid(unittest.TestCase):
    """NVDA says the line its caret lands on at Control+Home (`cursorManager.py` `_caretMovementScriptHelper`) and remembers the containers it said there, by their IDs: the next stop inside them does not say them again.
    Where the index was the ID, a wrapper the page had added could be taken for a container said earlier, and nobody noticed that Control+Home's was not kept (18166)."""

    def stop(self, *keys):
        records = run(('snap', wrapped(100, wrapper=False)), ('snap', wrapped(170)), *keys, ('page', tab(200)), ('page', focusin(3, 201)))
        return stops(records)[-1]

    def test_a_container_said_at_control_home_is_not_said_again_at_the_next_stop(self):
        self.assertEqual(self.stop(('page', control_home(180))), 'Tides, link')

    def test_without_control_home_the_stop_says_it(self):
        self.assertEqual(self.stop(), 'clickable, Tides, link')

    def test_what_control_home_says_is_no_part_of_the_speech(self):
        records = run(('snap', wrapped(100, wrapper=False)), ('snap', wrapped(170)), ('page', control_home(180)))
        self.assertEqual([r for r in records if r['kind'] == 'speech' and r['t'] >= 180], [])


if __name__ == '__main__': unittest.main()
