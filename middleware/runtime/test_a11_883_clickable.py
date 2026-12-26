"""A11-883: `clickable` is said of a node as NVDA's buffer last read it. Chromium on Windows sends no event when a click listener is added to an element or taken from it, so NVDA hears of the change only where something
else has it render the node again (`gecko_ia2.cpp`). The trees are the tests' own; that the predictor's speech and sweeps follow is run through NVDA's source where it is installed."""
import copy, json, os, pathlib, subprocess, sys, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from predictor import read_again
from test_replay import DOWNLOADS, HAVE, PYTHON

HERE = os.path.dirname(os.path.abspath(__file__))
CLICK, NONE = 'click', 'clickAncestor'


def node(uid, role='genericContainer', *kids, verb=NONE, **extra):
    return {'uid': uid, 'role': role, 'defaultActionVerb': verb, 'state': {}, **extra, 'kids': list(kids)}


def text(uid, words): return node(uid, 'staticText', name=words)


def tree(*top):
    """A tree of one document (uid 0) that holds `top`, its nodes depth first as a converted tree lists them."""
    nodes = []

    def place(made, depth):
        out = {key: value for key, value in made.items() if key != 'kids'}
        out.update(ix=len(nodes), depth=depth)
        nodes.append(out)
        ixs = [place(kid, depth + 1) for kid in made['kids']]
        if ixs: out['childrenIx'] = ixs
        return out['ix']

    place(node(0, 'rootWebArea', *top), 0)
    return {'nodes': nodes}


def clicks(*trees):
    """The uids that say `click` in the last of `trees`, read one after another."""
    kept = [copy.deepcopy(made) for made in trees]
    for before, after in zip(kept, kept[1:]): read_again.keep_read_actions(before, after)
    return {n['uid'] for n in kept[-1]['nodes'] if n['defaultActionVerb'] == CLICK}


def table(*rows, verb=NONE, inside=()):
    """A box (uid 1) that holds a table (2) of `rows`, or of the row group (3) that `inside` names with them."""
    held = [node(3, inside[0], *rows, verb=verb)] if inside else rows
    return tree(box(node(2, 'table', *held, verb=verb), verb=verb))


def row(uid, verb=NONE, **extra): return node(uid, 'row', node(uid + 1, 'cell', verb=verb), verb=verb, **extra)


def box(*kids, uid=1, **extra): return node(uid, 'genericContainer', *kids, **extra)


class AListenerAddedOrTakenAway(unittest.TestCase):
    def test_a_listener_added_to_a_node_already_there_is_not_heard(self):
        self.assertEqual(clicks(tree(box(text(2, 'a'))), tree(box(text(2, 'a'), verb=CLICK))), set())

    def test_a_listener_taken_away_is_still_heard(self):
        self.assertEqual(clicks(tree(box(verb=CLICK)), tree(box())), {1})

    def test_a_new_node_and_one_in_the_first_tree_have_the_action_they_have(self):
        self.assertEqual(clicks(tree(box(verb=CLICK))), {1})
        self.assertEqual(clicks(tree(), tree(box(verb=CLICK))), {1})

    def test_what_is_kept_lasts_until_the_node_is_rendered_again(self):
        first, listened = tree(box()), tree(box(verb=CLICK))
        self.assertEqual(clicks(first, listened, listened), set())
        self.assertEqual(clicks(first, listened, tree(box(node(2), verb=CLICK))), {1})

    def test_nothing_but_the_action_is_kept(self):
        before, after = tree(box(name='a')), tree(box(verb=CLICK, name='a', state={'offscreen': True}))
        read_again.keep_read_actions(before, after)
        self.assertEqual((after['nodes'][1]['defaultActionVerb'], after['nodes'][1]['state']), (NONE, {'offscreen': True}))


class RenderedAgain(unittest.TestCase):
    def after_a_change(self, before, after):
        return 1 in clicks(tree(box(*before)), tree(box(*after, verb=CLICK)))

    def test_by_a_child_of_its_own_added_removed_or_moved(self):
        self.assertTrue(self.after_a_change([], [node(2)]))
        self.assertTrue(self.after_a_change([node(2)], []))
        self.assertTrue(self.after_a_change([node(2), node(3)], [node(3), node(2)]))

    def test_not_by_what_is_added_deeper_down(self):
        self.assertFalse(self.after_a_change([node(2)], [node(2, 'genericContainer', node(3))]))

    def test_by_the_words_of_a_text_it_holds(self):
        self.assertTrue(self.after_a_change([text(2, 'a')], [text(2, 'b')]))

    def test_not_by_the_line_boxes_of_its_text(self):
        self.assertFalse(self.after_a_change([text(2, 'a')], [node(2, 'staticText', node(3, 'inlineTextBox'), name='a')]))

    def test_by_a_property_or_a_state_that_raises_an_event(self):
        for change in ({'name': 'n'}, {'description': 'd'}, {'value': 'v'}, {'restriction': 'disabled'}, {'state': {'collapsed': True}}):
            self.assertEqual(clicks(tree(box()), tree(box(verb=CLICK, **change))), {1}, change)

    def test_not_by_a_state_that_raises_none(self):
        for state in ({'offscreen': True}, {'focused': True}):
            self.assertEqual(clicks(tree(box()), tree(box(verb=CLICK, state=state))), set(), state)

    def test_a_node_moved_to_another_parent_is_with_what_it_holds(self):
        before = tree(box(node(3, 'genericContainer', node(4)), uid=1), box(uid=2))
        after = tree(box(uid=1), box(node(3, 'genericContainer', node(4, verb=CLICK), verb=CLICK), uid=2))
        self.assertEqual(clicks(before, after), {3, 4})

    def test_a_link_a_heading_or_an_image_is_whenever_its_parent_is_and_so_is_what_it_holds(self):
        for role in ('link', 'button', 'heading', 'image'):
            before = tree(box(node(2, role, node(3))))
            after = tree(box(node(2, role, node(3, verb=CLICK), verb=CLICK), node(4)))
            self.assertEqual(clicks(before, after), {2, 3}, role)

    def test_another_child_of_a_node_rendered_again_is_reused(self):
        self.assertEqual(clicks(tree(box(node(2))), tree(box(node(2, verb=CLICK), node(3)))), set())

    def test_a_new_row_in_a_row_group_renders_the_group_and_what_holds_it_but_not_what_holds_the_table(self):
        before = table(row(10), inside=('rowGroup',))
        after = table(row(10, verb=CLICK), row(20, verb=CLICK), verb=CLICK, inside=('rowGroup',))
        self.assertEqual(clicks(before, after), {2, 3, 10, 11, 20, 21})

    def test_a_new_row_of_a_table_renders_the_rows_after_it_again_and_not_those_before(self):
        before = table(row(10), row(30))
        after = table(row(10, verb=CLICK), row(20, verb=CLICK), row(30, verb=CLICK), verb=CLICK)
        self.assertEqual(clicks(before, after), {2, 20, 21, 30, 31})

    def test_a_row_that_changes_renders_its_cells_again_and_not_its_table(self):
        self.assertEqual(clicks(table(row(10)), table(row(10, verb=CLICK, name='n'))), {10, 11})

    def test_a_change_of_the_selection_of_a_list_renders_the_list_again(self):
        listed = lambda chosen, verb: tree(node(1, 'listBox', node(2, 'listBoxOption', selected=chosen == 2), node(3, 'listBoxOption', selected=chosen == 3), verb=verb))
        self.assertEqual(clicks(listed(2, NONE), listed(3, CLICK)), {1})

    def test_a_number_that_passes_to_another_element_takes_that_elements_action(self):
        before = tree(box(node(2, backendId=7), node(3, verb=CLICK, backendId=8)))
        after = tree(box(node(2, verb=CLICK, backendId=8)))
        self.assertEqual(clicks(before, after), {2})


class TheReadersNodes(unittest.TestCase):
    def test_the_list_of_nodes_it_was_given_is_left_as_it_was(self):
        before, after = tree(box()), tree(box(verb=CLICK))
        given = after['nodes']; as_read = copy.deepcopy(given)
        read_again.keep_read_actions(before, after)
        self.assertEqual((given, after['nodes'][1]['defaultActionVerb']), (as_read, NONE))


SCRIPT = """import copy, json, sys
sys.path.insert(0, '.')
from predictor import read_again
from predictor.predictor import Predictor

def read(listener, documents=1, t=1000):
    snap = json.load(open(sys.argv[1]))
    nodes = snap['nodes']
    for n in nodes: n['defaultActionVerb'] = 'clickAncestor'
    target = next(n for n in nodes if n['role'] == 'banner')
    if listener: target['defaultActionVerb'] = 'click'
    nodes[0]['uid'] += 10000 * (documents - 1)
    return dict(snap, sel=None, t=t, page=1, why=['mutation'])      # no key: a tree after a key is no part of the load

def said(*reads):
    records = []
    predictor = Predictor(records.append, sweeps=True)
    for n, snap in enumerate(reads): predictor.on_snapshot(dict(snap, t=1000 + 100 * n))
    predictor.finish()
    return {kind: any('clickable' in json.dumps(r.get('lists' if kind == 'sweep' else 'text')) for r in records if r['kind'] == kind) for kind in ('speech', 'sweep')}

print(json.dumps({'first': said(read(True)), 'late': said(read(False), read(True)), 'reload': said(read(False), read(True, documents=2))}))"""


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class ThePredictor(unittest.TestCase):
    def test_speech_and_sweeps_say_clickable_of_a_listener_nvda_read(self):
        out = subprocess.run([str(PYTHON), '-I', '-c', SCRIPT, os.path.join(HERE, 'fixtures', 'a11-770', 'nav-buttons', 'snapshot.json')], cwd=HERE, capture_output=True, text=True, timeout=300,
                             env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        found = json.loads(out.stdout.splitlines()[-1])
        self.assertEqual(found['first'], {'speech': True, 'sweep': True})
        self.assertEqual(found['late'], {'speech': False, 'sweep': False})
        self.assertTrue(found['reload']['speech'])      # a new document is a new buffer (its sweep is the first one's, of the same tree)


if __name__ == '__main__': unittest.main()
