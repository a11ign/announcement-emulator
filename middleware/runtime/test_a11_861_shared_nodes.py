"""A11-861: the trees the predictor keeps of a page hold one object for what did not change. Each read arrives as JSON and was parsed into objects of its own: 16 trees of a page of 2,318 nodes are about 90 MB.

The sharing is tried on trees of the tests' own. That the predictor uses it is run through NVDA's source where it is installed, over two reads of the snapshot of `fixtures/a11-770/nav-buttons`."""
import copy, json, os, pathlib, subprocess, sys, unittest

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import focus_tree
from predictor import as_at_focus, names, read_again, trees
from test_aria_hidden import HAVE, PYTHON, DOWNLOADS

HERE = os.path.dirname(os.path.abspath(__file__))


def node(uid, name, **extra): return {'ix': uid - 100, 'uid': uid, 'backendId': uid, 'depth': 1, 'role': 'button', 'name': name, 'childrenIx': [], 'state': {'focusable': True}, 'wordStarts': [0], **extra}


def tree(*nodes):
    root = node(100, 'A page', depth=0, role='rootWebArea', childrenIx=[n['ix'] for n in nodes])
    return {'nodes': [root, *nodes], 'focusIx': nodes[0]['ix'], 'sel': {}, 'url': 'http://x/', 't': 1, 'page': 1}


def read(made):
    """A tree as the runtime is given it: parsed from JSON, so that no object of it is one of another tree."""
    return json.loads(json.dumps(made))


def shared(before, after):
    read_again.share_nodes(before, after)
    return after


class Sharing(unittest.TestCase):
    def setUp(self):
        self.before = read(tree(node(101, ''), node(102, 'Cancel')))
        self.after = read(tree(node(101, ''), node(102, 'Close'), node(103, 'Help')))
        self.as_read = copy.deepcopy((self.before, self.after))

    def test_an_equal_node_is_the_same_object_in_both_trees(self):
        self.assertIs(shared(self.before, self.after)['nodes'][1], self.before['nodes'][1])

    def test_a_node_is_found_by_its_uid_wherever_it_is_in_the_tree_before(self):
        before = dict(self.before, nodes=self.before['nodes'][::-1])
        self.assertIs(shared(before, self.after)['nodes'][1], self.before['nodes'][1])

    def test_a_changed_node_keeps_its_own_object_and_takes_the_equal_values(self):
        own = self.after['nodes'][2]; was = self.before['nodes'][2]
        self.assertIs(shared(self.before, self.after)['nodes'][2], own)
        self.assertEqual(own['name'], 'Close')
        for key in ('state', 'wordStarts', 'childrenIx', 'role'): self.assertIs(own[key], was[key], key)

    def test_a_value_of_another_type_is_not_taken(self):
        self.before['nodes'][2]['state'] = []
        self.after['nodes'][2]['state'] = {}
        self.assertEqual(shared(self.before, self.after)['nodes'][2]['state'], {})

    def test_a_new_node_is_left_alone(self):
        own = self.after['nodes'][3]; state = own['state']
        self.assertIs(shared(self.before, self.after)['nodes'][3], own)
        self.assertIs(own['state'], state)

    def test_sharing_changes_neither_tree(self):
        shared(self.before, self.after)
        self.assertEqual((self.before, self.after), self.as_read)

    def test_what_makes_a_tree_from_the_new_one_leaves_the_old_one_as_it_was(self):
        after = trees.index_children(shared(self.before, self.after))
        focused = as_at_focus.focused_on(after, after['nodes'][2], name='Shut', offscreen=True, described={'description': 'now'}, shown=True)
        named = names.named_while_focused(after, 101, 'Named')
        grafted = focus_tree.graft(after, {'focusTree': {'ancestors': [101], 'nodes': [{'ix': 0, 'depth': 0, 'backendId': 200, 'role': 'menuItem', 'name': 'Open'}]}})
        self.assertEqual((focused['nodes'][2]['name'], named['nodes'][1]['name'], len(grafted['nodes'])), ('Shut', 'Named', len(after['nodes']) + 1))      # each did change what it made
        self.assertEqual(self.before, self.as_read[0])


SCRIPT = """import json, sys
sys.path.insert(0, '.')
from predictor import as_at_focus, names, read_again, trees
from predictor.predictor import Predictor

def read(t, last_name):
    snap = dict(json.load(open(sys.argv[1])), sel=None, t=t, page=1)
    snap['nodes'][-1]['name'] = last_name
    return snap

predictor = Predictor(lambda record: None, sweeps=False)
predictor.on_snapshot(read(1000, 'Before'))
predictor.on_snapshot(read(1100, 'After'))
first, second = predictor.pages[1].trees
print(json.dumps({'nodes': len(first['nodes']), 'shared': sum(a is b for a, b in zip(first['nodes'], second['nodes'])),
                  'indexed': all(n is second['_pos'][n['ix']] for n in second['nodes'])}))"""


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class ThePredictor(unittest.TestCase):
    def test_two_reads_of_a_page_hold_one_object_for_each_unchanged_node(self):
        out = subprocess.run([str(PYTHON), '-I', '-c', SCRIPT, os.path.join(HERE, 'fixtures', 'a11-770', 'nav-buttons', 'snapshot.json')], cwd=HERE, capture_output=True, text=True, timeout=300,
                             env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        found = json.loads(out.stdout.splitlines()[-1])
        self.assertEqual((found['shared'], found['indexed']), (found['nodes'] - 1, True))      # all but the one whose name changed


if __name__ == '__main__': unittest.main()
