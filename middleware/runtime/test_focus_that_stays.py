"""A11-228: a page read again while the focus stands still says nothing of it but a state that has changed.

NVDA announces a focus once, at the browser's focus event. What comes after is a change of state, of which it says the state alone (`source/NVDAObjects/__init__.py:1341` `event_stateChange`, reason CHANGE). Where NVDA's
Tab goes on from its own place on the page, Foresay announces the stop before a tree shows it, and the tree it holds has the focus where the browser had left it. The next tree then looked like a move, and the control
was said a second time: only where a tree happened to be read before the next key, so what a page said followed how busy the computer was.

Run through NVDA's source where it is installed, over small trees made here."""
import json, os, pathlib, subprocess, sys, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_replay import DOWNLOADS, HAVE, PYTHON

HERE = os.path.dirname(os.path.abspath(__file__))

SCRIPT = """import json, sys
sys.path.insert(0, '.')
from predictor.predictor import Predictor

def node(role, *kids, **extra): return (dict({'role': role, 'state': {}, 'defaultActionVerb': 'none', 'standardActions': [], 'hasPopup': '', 'language': 'en-US', 'name': ''}, **extra), kids)

def tree(focus=None, **button):
    nodes = []; url = 'http://stays.test/'
    def place(made, depth, index, parent):
        raw, kids = made; raw = dict(raw, ix=len(nodes), uid=len(nodes) + 1, backendId=len(nodes) + 1, depth=depth, indexInParent=index, parentIx=parent, childrenIx=[])
        nodes.append(raw)
        raw['childrenIx'] = [place(kid, depth + 1, i, raw['ix']) for i, kid in enumerate(kids)]
        return raw['ix']
    text = lambda name: node('staticText', name=name)
    place(node('rootWebArea', node('navigation', node('link', text('One'), name='One', url=url + 'one', state={'focusable': True})), node('button', text('Menu'), name='Menu', state={'focusable': True, **button}),
               name='Stays', url=url, docUrl=url, docTitle='Stays', docLoaded=True, state={'focusable': True}), 0, 0, None)
    at = 0 if focus is None else next(n['ix'] for n in nodes if n['name'] == focus and n['role'] != 'staticText')
    nodes[at]['state'] = dict(nodes[at]['state'], focused=True)
    return {'nodes': nodes, 'focusIx': at, 'url': url, 'title': 'Stays', 'sel': None, 'ms': 1, 'page': 1}

def walk(*steps, tells):
    # What is said after the load. A step is a tree and whether the focus moved to where it is. After each, the document reads the tree from before the key again: `tab_from_the_caret` does, as it asks where
    # NVDA's Tab goes, while the page's newest tree is still the one from before the key.
    records = []; predictor = Predictor(records.append, sweeps=False); t = 1000; held = dict(tree(collapsed=True), t=t, why=['mutation'])
    predictor.on_snapshot(held)
    for snap, moved in steps:
        t += 1000; focused = snap['nodes'][snap['focusIx']]
        if moved and tells: predictor.on_page_event({'e': 'focusin', 'url': snap['url'], 'page': 1, 't': t, 'backendNodeId': focused['backendId'], 'tag': 'a'})
        for later in (10, 300) if moved else (10,): predictor.on_snapshot(dict(snap, t=t + later, why=['focusin' if moved else 'mutation']))
        predictor.read_from(held); predictor.doc.refresh()
    return [[r['cause'], r['text']] for r in records if r['kind'] == 'speech' and r['cause'] != 'load']

link = tree('One', collapsed=True)
shut, opened = tree('Menu', collapsed=True), tree('Menu', expanded=True)
print(json.dumps({how: {
    'read once': walk((link, True), (link, False), tells=tells), 'read again': walk((link, True), (link, False), (link, False), (link, False), tells=tells),
    'opened': walk((shut, True), (shut, False), (opened, False), (opened, False), tells=tells)} for how, tells in (('told by the page', True), ('seen in the trees', False))}))"""


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class TheFocusStays(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        out = subprocess.run([str(PYTHON), '-I', '-c', SCRIPT], cwd=HERE, capture_output=True, text=True, timeout=300, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
        assert out.returncode == 0, out.stderr[-3000:]
        cls.said = json.loads(out.stdout.splitlines()[-1])

    def test_a_page_read_again_says_what_it_said_read_once(self):
        for how, said in self.said.items():
            with self.subTest(how):
                self.assertEqual([cause for cause, _ in said['read once']], ['focus'])
                self.assertEqual(said['read again'], said['read once'])

    def test_a_state_that_changes_is_said_once_and_alone(self):
        for how, said in self.said.items():
            with self.subTest(how):
                self.assertEqual([cause for cause, _ in said['opened']], ['focus', 'state'])
                self.assertEqual(said['opened'][1][1], 'expanded')


if __name__ == '__main__': unittest.main()
