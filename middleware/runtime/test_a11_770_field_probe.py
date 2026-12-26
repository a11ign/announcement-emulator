"""A11-770: the focus object of NVDA follows the node it was on when the tree is read again with other indexes.

A node's index is its place in one read of the tree, renumbered at every read; its `uid` is the page's. `LiveDoc.settle` and `refresh_in_place` pointed NVDA's focus chain at the node that had the same index in the new read. On a page
whose tree grew before the focused editor (18181's cell editor: 230 in the read of its focus, 458 in the read of its first typed key) the focus object became another node (a table row of no state), `speakTypedCharacters` found no
editable focus, and the six typed keys of the walk were not spoken where the fleet's NVDA echoed them. Run through NVDA's source where it is installed (a snapshot of `sample-suite/pages/a11-770/nav-buttons.html`, its buttons permuted)."""
import json, os, pathlib, subprocess, sys, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_aria_hidden import HAVE, PYTHON, DOWNLOADS

HERE = os.path.dirname(os.path.abspath(__file__))

SCRIPT = """import json, sys
sys.path.insert(0, '.')
from predictor import nvda as predictor_nvda
nvda = predictor_nvda.boot_nvda()
import api
snap = json.load(open(sys.argv[1])); snap = dict(snap, sel=None, t=0)
target = len(snap['nodes']) - 1      # the last node of the page: a button the focus is on

def permuted(snap, order):
    # the same page read again with its nodes in another order: every `ix` and `childrenIx` renumbered, every `uid` as it was
    where = {old: new for new, old in enumerate(order)}
    nodes = [dict(snap['nodes'][old], ix=where[old], childrenIx=[where[c] for c in snap['nodes'][old]['childrenIx']]) for old in order]
    return dict(snap, nodes=nodes, focusIx=where[snap['focusIx']])

def uid_of_focus(): return api.getFocusObject().IAccessibleObject.pn.raw.get('uid')

snap = dict(snap, focusIx=target)
session = predictor_nvda.SnapshotSession(snap)
doc = nvda.live.LiveDoc(session=session)
doc.set_focus(doc.obj(target))
before = uid_of_focus(); wanted = snap['nodes'][target]['uid']
order = list(range(len(snap['nodes']))); order[1], order[target] = order[target], order[1]      # a node of the page moves to the focused one's index, and the focused one to its
if order[1] == 0: raise SystemExit('the page is too small')
session.snap = permuted(snap, order)
doc.settle(acted=True)
after = uid_of_focus()
# the focused object re-pointed at a tree read again with other indexes (a focus-mode arrow key)
doc = nvda.live.LiveDoc(session=predictor_nvda.SnapshotSession(snap)); doc.set_focus(doc.obj(target))
doc.s.snap = permuted(snap, order); doc.refresh(); doc.repoint(api.getFocusObject())
print(json.dumps({'wanted': wanted, 'before': before, 'after': after, 'repointed': uid_of_focus()}))"""


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class FocusObjectAcrossReads(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        out = subprocess.run([str(PYTHON), '-I', '-c', SCRIPT, os.path.join(HERE, 'fixtures', 'a11-770', 'nav-buttons', 'snapshot.json')], cwd=HERE, capture_output=True, text=True, timeout=300,
                             env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
        assert out.returncode == 0, out.stderr[-2000:]
        cls.found = json.loads(out.stdout.splitlines()[-1])

    def test_the_focus_object_is_on_the_node_it_was_on_before_the_tree_was_read_again(self):
        self.assertEqual(self.found['before'], self.found['wanted'])
        self.assertEqual(self.found['after'], self.found['wanted'])

    def test_a_focused_object_is_repointed_at_its_node_of_the_new_read(self):
        self.assertEqual(self.found['repointed'], self.found['wanted'])


if __name__ == '__main__': unittest.main()
