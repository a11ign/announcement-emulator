"""A11-841: a tree read after a key can have no focus node (`focusIx` -1, or a node a sweep cut from the tree). `LiveDoc.gain_focus` looked it up anyway and raised `KeyError`, on the Enter of the form-field probe.

`fixtures/collapsed-form-fields/snapshot.json` is the tree `test_probe_caret.py` sweeps: its focus is on a button. Here the same tree is read with the focus nowhere, through the real sweep and NVDA's own objects."""
import json, os, pathlib, subprocess, unittest

from test_aria_hidden import HAVE, PYTHON, DOWNLOADS

HERE = pathlib.Path(__file__).resolve().parent

PROBE = """import json, sys
sys.path.insert(0, '.')
import sweeper
from predictor import nvda
modules = nvda.boot_nvda()
driver = modules.driver
import globalVars

focused = dict(json.load(open(sys.argv[1])), sel=None, t=0)
def nowhere(focus_ix): return dict(focused, focusIx=focus_ix, nodes=[dict(n, state={k: v for k, v in n.get('state', {}).items() if k != 'focused'}) for n in focused['nodes']])

out = {}
for label, snap in (('focused', focused), ('nowhere', nowhere(-1))):
    found = sweeper.sweep_snapshot(snap, modules)
    out[label] = {'formFields': found['lists']['formFields'], 'errors': found['errors']}

def said(act):
    i = len(driver.SPY.sequences)
    try: act()
    except Exception as e: return f'{type(e).__name__}: {e}'
    driver._flush(); return driver.SPY.text_since(i)

def in_the_tree_read_last():
    pn = globalVars.focusObject.IAccessibleObject.pn
    return doc.world.by_ix.get(pn.ix) is pn

session = nvda.SnapshotSession(focused)
doc = modules.livepage.LivePage(session=session)
out['onANode'] = said(lambda: doc.settle(moves_focus=True))
for label, focus_ix in (('noNode', -1), ('cutNode', 9999)):
    session.snap = nowhere(focus_ix)
    out[label] = {'said': said(lambda: doc.settle(moves_focus=True)), 'focus': globalVars.focusObject.name, 'inTheTreeReadLast': in_the_tree_read_last()}
    session.snap = focused
    out[label]['back'] = said(doc.settle)

session.snap = nowhere(-1)
doc.b.passThrough = True      # focus mode: Tab goes to the page and `press` delivers the focus itself
out['tabInFocusMode'] = {'said': said(lambda: doc.press('tab')), 'inTheTreeReadLast': in_the_tree_read_last()}
doc.b.passThrough = False

# the node that had the focus changes in the read that finds the focus nowhere
session.snap = focused; doc.settle()
gone_focus = nowhere(-1)
session.snap = dict(gone_focus, nodes=[dict(n, state=dict(n['state'], expanded=True)) if n['ix'] == focused['focusIx'] else n for n in gone_focus['nodes']])
out['stateOfTheFormerFocus'] = said(doc.settle)

# the focused object's node is gone and the new tree is too short to have its number: what a focus mode arrow reads after
session.snap = focused; doc.refresh(); doc.gain_focus()
held = globalVars.focusObject
session.snap = dict(nowhere(-1), nodes=[dict(focused['nodes'][0], childrenIx=[])])
doc.refresh()
out['repointOfAGoneNode'] = said(lambda: doc.repoint(held))
print(json.dumps(out))"""


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class WithNvda(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        out = subprocess.run([str(PYTHON), '-I', '-c', PROBE, str(HERE / 'fixtures' / 'collapsed-form-fields' / 'snapshot.json')], cwd=HERE, capture_output=True, text=True, timeout=300,
                             env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
        assert out.returncode == 0, out.stderr[-3000:]
        cls.found = json.loads(out.stdout.splitlines()[-1])

    def test_a_sweep_of_a_tree_with_no_focus_raises_no_error_and_lists_the_same(self):
        self.assertEqual(self.found['nowhere']['errors'], [])
        self.assertEqual(self.found['nowhere']['formFields'], self.found['focused']['formFields'])

    def test_a_focus_on_a_node_is_said(self):
        self.assertIn('Menu', self.found['onANode'])

    def test_a_focus_on_no_node_says_nothing_and_keeps_the_focus_object_in_the_tree_read_last(self):
        for label in ('noNode', 'cutNode'):
            with self.subTest(label):
                found = self.found[label]
                self.assertEqual((found['said'], found['focus'], found['inTheTreeReadLast']), ('', 'Menu', True))

    def test_a_focus_that_comes_back_to_a_node_is_said(self):
        for label in ('noNode', 'cutNode'):
            with self.subTest(label): self.assertIn('Menu', self.found[label]['back'])

    def test_a_tab_in_focus_mode_that_leaves_the_focus_nowhere_says_nothing_and_keeps_the_focus_object_in_the_tree_read_last(self):
        self.assertEqual(self.found['tabInFocusMode'], {'said': '', 'inTheTreeReadLast': True})

    def test_a_state_change_of_the_node_that_had_the_focus_is_still_said(self):
        self.assertIn('expanded', self.found['stateOfTheFormerFocus'])

    def test_the_focused_object_of_a_node_that_is_gone_is_left_as_it_was(self):
        self.assertEqual(self.found['repointOfAGoneNode'], '')


if __name__ == '__main__': unittest.main()
