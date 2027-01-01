"""A11-1254: an ancestor of the focus says a state only where its states changed.

`LiveDoc.settle` offered a state change to the focus and to every one of its ancestors each time a later tree came. An ancestor that was never spoken has no kept states, and NVDA's `event_stateChange` (`NVDAObjects/__init__.py`) then says all
of them: "opens dialog", of a button that holds the focus, said in one reading and not in the next, by whether a tree came after the focus was told. Chromium raises a state change on a node whose states changed, and on no other.
Run through NVDA's source where it is installed, over trees made here."""
import json, os, pathlib, subprocess, sys, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_aria_hidden import HAVE, PYTHON, DOWNLOADS

HERE = os.path.dirname(os.path.abspath(__file__))

SCRIPT = """import json, sys
sys.path.insert(0, '.')
from predictor import nvda as predictor_nvda
nvda = predictor_nvda.boot_nvda()
driver = nvda.driver

def node(ix, role, name='', kids=(), state=None, **more):
    return dict(ix=ix, uid=100 + ix, depth=ix, role=role, name=name, nameFrom='contents', childrenIx=list(kids), state=state or {}, **more)

def tree(outer, focus=None, shift=False, moved=False, popup='dialog', role='button', sort=None, uids=True, outer_uid=101):
    # a document, a button that opens a dialog, and the focus on a button inside it; `shift` puts a node before them, so that every index moves
    first = 2 if shift else 1
    nodes = [node(0, 'rootWebArea', 'A page', [1, first] if shift else [1])]
    if shift: nodes.append(dict(node(1, 'staticText', 'New'), uid=999))
    nodes.append(dict(node(first, role, 'Menu', [first + 1], dict({'focusable': True}, **outer), htmlTag='div', hasPopup=popup, sortDirection=sort), uid=outer_uid))
    nodes.append(dict(node(first + 1, 'button', 'Close', [], dict({'focusable': True, 'focused': True}, **(focus or {})), htmlTag='button'), uid=102))
    focus_ix = first + 1
    if moved:      # a second button beside the focused one, which the focus goes to
        focus_ix = first + 2; nodes[first]['childrenIx'].append(focus_ix); del nodes[first + 1]['state']['focused']
        nodes.append(dict(node(focus_ix, 'button', 'Apply', [], {'focusable': True, 'focused': True}, htmlTag='button'), uid=103))
    else:
        nodes[first]['childrenIx'].append(first + 2); nodes.append(dict(node(first + 2, 'button', 'Apply', [], {'focusable': True}, htmlTag='button'), uid=103))
    if not uids: nodes = [{k: v for k, v in n.items() if k != 'uid'} for n in nodes]
    return dict(nodes=nodes, focusIx=focus_ix, sel=None, t=0, url='http://x/')

def said(act):
    i = len(driver.SPY.sequences); act(); driver._flush(); return driver.SPY.text_since(i)

def after(before, *later, moves=True):
    session = predictor_nvda.SnapshotSession(before)
    doc = nvda.live.LiveDoc(session=session)
    said(lambda: doc.settle(moves_focus=True))
    out = []
    for snap in later:
        session.snap = snap
        out.append(said(lambda: doc.settle(acted=True, stayed=True)))
    return out

def after_a_read_that_raises_nothing(before, later):
    # a scroll or an NVDA+Tab reads the tree again and delivers no event; the change is still to be said at the next one
    session = predictor_nvda.SnapshotSession(before)
    doc = nvda.live.LiveDoc(session=session)
    said(lambda: doc.settle(moves_focus=True))
    session.snap = later; doc.refresh_in_place()
    return [said(lambda: doc.settle(acted=True, stayed=True))]

def after_an_action_that_moves_the_focus(before, later):
    session = predictor_nvda.SnapshotSession(before)
    doc = nvda.live.LiveDoc(session=session)
    said(lambda: doc.settle(moves_focus=True))
    session.snap = later
    return [said(lambda: doc.settle(moves_focus=True, acted=True)), said(lambda: doc.settle(acted=True, stayed=True))]

def focus_announced_in_another_state():
    # the focus is announced expanded, from a tree whose changes nothing is offered; the next tree has it collapsed, as the first one did
    session = predictor_nvda.SnapshotSession(tree(collapsed, focus=collapsed))
    doc = nvda.live.LiveDoc(session=session)
    session.snap = tree(collapsed, focus=expanded)
    said(lambda: doc.settle(moves_focus=True))
    session.snap = tree(collapsed, focus=collapsed)
    return [said(lambda: doc.settle(acted=True, stayed=True))]

collapsed, expanded = {'collapsed': True}, {'expanded': True}
print(json.dumps({
    'nothingChanged': after(tree(collapsed), tree(collapsed)),
    'nothingChangedAndMoved': after(tree(collapsed), tree(collapsed, shift=True)),
    'onlyScrolled': after(tree(collapsed), tree(dict(collapsed, offscreen=True))),
    'ancestorExpanded': after(tree(collapsed), tree(expanded), tree(expanded), tree(collapsed)),
    'changedInAReadThatRaisedNothing': after_a_read_that_raises_nothing(tree(collapsed), tree(expanded)),
    'changedAsTheFocusMoved': after_an_action_that_moves_the_focus(tree(collapsed), tree(expanded, moved=True)),
    'movedWithNoChange': after_an_action_that_moves_the_focus(tree(collapsed), tree(collapsed, moved=True)),
    'popupKindChanged': after(tree(collapsed), tree(collapsed, popup='menu')),
    'sortChanged': after(tree({}, popup=None, role='columnHeader', sort='ascending'), tree({}, popup=None, role='columnHeader', sort='descending')),
    'noIds': after(tree(collapsed, uids=False), tree(collapsed, uids=False), tree(expanded, uids=False)),
    'newAncestor': after_an_action_that_moves_the_focus(tree(collapsed), tree(collapsed, moved=True, shift=True, outer_uid=201, role='genericContainer')),
    'focusBackAsItWas': focus_announced_in_another_state(),
    'focusPressed': after(tree(collapsed), tree(collapsed, focus={'expanded': True}), tree(collapsed, focus={'expanded': True})),
}))"""


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class StateOfAnAncestor(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        out = subprocess.run([str(PYTHON), '-I', '-c', SCRIPT], cwd=HERE, capture_output=True, text=True, timeout=300, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
        assert out.returncode == 0, out.stderr[-2000:]
        cls.said = json.loads(out.stdout.splitlines()[-1])

    def test_an_ancestor_that_did_not_change_says_nothing(self):
        self.assertEqual(self.said['nothingChanged'], [''])

    def test_an_ancestor_found_at_another_index_says_nothing(self):
        self.assertEqual(self.said['nothingChangedAndMoved'], [''])

    def test_an_ancestor_that_only_left_the_screen_says_nothing(self):
        self.assertEqual(self.said['onlyScrolled'], [''])

    def test_an_ancestor_that_changed_says_its_states_once(self):
        changed, again, back = self.said['ancestorExpanded']
        self.assertIn('expanded', changed)
        self.assertEqual(again, '')
        self.assertIn('collapsed', back)

    def test_a_change_first_seen_by_a_read_that_raises_no_event_is_still_said(self):
        self.assertIn('expanded', self.said['changedInAReadThatRaisedNothing'][0])

    def test_an_ancestor_that_changed_as_the_focus_moved_says_so_then(self):
        moved, again = self.said['changedAsTheFocusMoved']
        self.assertEqual(moved.split('\n')[1:], ['expanded  opens dialog'])      # after the focus's own line
        self.assertEqual(again, '')

    def test_an_ancestor_that_did_not_change_as_the_focus_moved_says_no_state(self):
        moved, again = self.said['movedWithNoChange']
        self.assertEqual(moved.split('\n')[1:], [])      # the focus's own line alone
        self.assertEqual(again, '')

    def test_another_kind_of_popup_is_a_change(self):
        self.assertIn('sub Menu', self.said['popupKindChanged'][0])

    def test_another_sort_of_a_column_is_a_change(self):
        self.assertIn('sorted descending', self.said['sortChanged'][0])

    def test_a_tree_with_no_ids_is_matched_by_index(self):
        unchanged, changed = self.said['noIds']
        self.assertEqual(unchanged, '')
        self.assertIn('expanded', changed)

    def test_an_ancestor_new_to_the_tree_has_changed_no_state(self):
        moved, again = self.said['newAncestor']
        self.assertEqual(moved.split('\n')[1:], [])
        self.assertEqual(again, '')

    def test_the_focus_is_offered_every_tree_whatever_the_last_offered_one_held(self):
        self.assertEqual(self.said['focusBackAsItWas'], ['collapsed'])

    def test_the_focus_says_its_own_change_once(self):
        changed, again = self.said['focusPressed']
        self.assertEqual(changed, 'expanded')
        self.assertEqual(again, '')


if __name__ == '__main__': unittest.main()
