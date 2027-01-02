"""A11-1233: 500 Tabs 40 ms apart left the runtime minutes behind, since NVDA's buffer was built again from every node at each focus move and at each read of the tree. A tree that differs from the one the buffer was
built from only in which nodes have the focus and which are off the screen now patches those two states in the buffer in use. What the buffer holds, and where its caret is, must be what building it again gives.

Run through NVDA's source where it is installed, over the snapshot of `fixtures/a11-770/nav-buttons`."""
import json, os, pathlib, subprocess, sys, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from test_aria_hidden import HAVE, PYTHON, DOWNLOADS

HERE = os.path.dirname(os.path.abspath(__file__))

SCRIPT = """import json, sys
sys.path.insert(0, '.')
from predictor import nvda as predictor_nvda
nvda = predictor_nvda.boot_nvda()
import driver, standin

base = json.load(open(sys.argv[1])); base = dict(base, sel=None, t=0)
BUTTONS = [at for at, node in enumerate(base['nodes']) if node['role'] == 'button']

def changed(changes, uids=True):
    \"\"\"The snapshot with the fields of `changes`, {place in the list: fields}, put over its nodes'.\"\"\"
    nodes = [{**node, **changes.get(at, {})} for at, node in enumerate(base['nodes'])]
    if not uids: nodes = [{key: value for key, value in node.items() if key != 'uid'} for node in nodes]
    return dict(base, nodes=nodes)

def state(at, **states): return {'state': {**base['nodes'][at].get('state', {}), **states}}

TEXT = next(at for at, node in enumerate(base['nodes']) if node['role'] == 'staticText')

def fields(field):
    \"\"\"A field of a buffer and all below it, with its attributes as a dictionary: the order they were set in says nothing.\"\"\"
    if isinstance(field, standin.TextField): return [field.text, field.attrs]
    return [field.id[1], field.is_block, field.is_hidden, field.attrs, [fields(kid) for kid in field.kids]]

def held(doc):
    buffer = driver.L.buffers[doc.b._h]
    return {'fields': fields(buffer.root), 'caret': buffer.sel[0]}

def read_again(after, before=None, uids=True):
    \"\"\"A buffer of `before` with its caret on the last line, then the read of `after`: whether the buffer was kept, what it holds, and what a buffer built again from `after` holds.\"\"\"
    before = before or changed({}, uids)
    docs = []
    for rebuild in (False, True):
        doc = nvda.live.LiveDoc(session=predictor_nvda.SnapshotSession(before))
        driver.set_caret(doc.b, driver.L.buffers[doc.b._h].root.length - 1)
        handle = doc.b._h
        if rebuild: doc._built = None
        doc.s.snap = after; doc.refresh()
        docs.append((doc.b._h == handle, held(doc)))
    return {'kept': docs[0][0], 'read': docs[0][1], 'built': docs[1][1]}

first, last = BUTTONS[0], BUTTONS[-1]
focus_moved = changed({first: state(first, focused=True), last: state(last, focused=False)})
off_screen = changed({first: state(first, offscreen=True), last: state(last, offscreen=False)})
found = {
    'focus': read_again(focus_moved, before=changed({last: state(last, focused=True)})),
    'off the screen': read_again(off_screen),
    'back on it': read_again(changed({first: state(first, offscreen=False)}), before=off_screen),
    'renamed': read_again(changed({TEXT: {'name': 'Other words'}})),
    'another state': read_again(changed({first: state(first, expanded=True)})),
    'a node fewer': read_again(dict(base, nodes=base['nodes'][:-1])),
    'no ids': read_again(changed({first: state(first, focused=True)}, uids=False), uids=False),
}
found['bits'] = {name: 'IAccessible::state_%d' % standin.CONST[constant] for name, constant in (('focus', 'STATE_SYSTEM_FOCUSED'), ('off the screen', 'STATE_SYSTEM_OFFSCREEN'))}
world = nvda.live.LiveDoc(session=predictor_nvda.SnapshotSession(base)).world
found['buttons'] = [world.by_ix[base['nodes'][at]['ix']].unique_id for at in (first, last)]      # a field is known by its node's ID, not its place in the list (A11-1254)
print(json.dumps(found))"""


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class KeptBuffer(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        out = subprocess.run([str(PYTHON), '-I', '-c', SCRIPT, os.path.join(HERE, 'fixtures', 'a11-770', 'nav-buttons', 'snapshot.json')], cwd=HERE, capture_output=True, text=True, timeout=300,
                             env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
        assert out.returncode == 0, out.stderr[-2000:]
        cls.found = json.loads(out.stdout.splitlines()[-1])

    def attributes(self, case, unique_id):
        """The attributes of the field the buffer of `case` has for the node NVDA knows as `unique_id`."""
        waiting = [self.found[case]['read']['fields']]
        while waiting:
            field = waiting.pop()
            if len(field) == 2: continue      # a text
            if field[0] == unique_id: return field[3]
            waiting += field[4]
        raise AssertionError(f'no field of the node {unique_id}')

    def holding(self, case, bit):
        """How many fields of the buffer of `case` have the state `bit`."""
        return json.dumps(self.found[case]['read']).count(f'"{self.found["bits"][bit]}"')

    def assert_as_built_again(self, case, kept):
        found = self.found[case]
        self.assertEqual(found['kept'], kept, case)
        self.assertEqual(found['read'], found['built'], case)

    def test_a_focus_that_moved_keeps_the_buffer_and_says_where_it_is(self):
        self.assert_as_built_again('focus', kept=True)
        says = [self.attributes('focus', button).get(self.found['bits']['focus']) for button in self.found['buttons']]
        self.assertEqual((says[0], says[-1]), ('1', None))

    def test_what_the_page_scrolled_off_the_screen_and_back_keeps_the_buffer(self):
        self.assert_as_built_again('off the screen', kept=True)
        self.assert_as_built_again('back on it', kept=True)
        self.assertGreater(self.holding('off the screen', 'off the screen'), self.holding('back on it', 'off the screen'))

    def test_anything_else_that_differs_builds_the_buffer_again(self):
        for case in ('renamed', 'another state', 'a node fewer'): self.assert_as_built_again(case, kept=False)
        self.assertIn('Other words', json.dumps(self.found['renamed']['read']))

    def test_a_tree_with_no_ids_is_built_again(self):
        self.assert_as_built_again('no ids', kept=False)


if __name__ == '__main__': unittest.main()
