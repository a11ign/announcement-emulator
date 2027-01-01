"""A11-1204: the passes of `predictor/read_again.py` over two trees work out once what they all ask (where each node is, what it holds, what an event names, what is rendered again), and say what they said when each
worked it out for itself. Tried on made trees from fixed seeds, and, where NVDA's source is installed, over reads of the snapshot of `fixtures/a11-770/nav-buttons` through the predictor."""
import contextlib, copy, io, json, os, pathlib, random, subprocess, sys, tempfile, types, unittest
from unittest import mock

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import page_reader, sweeper
from predictor import read_again, trees
from test_aria_hidden import HAVE, PYTHON, DOWNLOADS

HERE = os.path.dirname(os.path.abspath(__file__))
ROLES = ('generic', 'section', 'listBox', 'row', 'rowGroup', 'cell', 'columnHeader', 'link', 'button', 'staticText', 'image', 'heading', 'textField', 'iframe', 'inlineTextBox')
FLAGS = ('buffered', 'renderedAlone', 'namedWhileEmpty', 'defaultActionVerb')
SEEDS, READS = range(40), 12


def made(rng, ids, depth=0):
    """A node of a made page, with what it holds under `kids`: the model the reads are made of."""
    role = 'rootWebArea' if depth == 0 else rng.choice(ROLES)
    node = {'id': next(ids), 'role': role, 'name': rng.choice(('', 'Play', 'Next', 'Total')), 'state': {}, 'defaultActionVerb': 'click' if rng.random() < 0.3 else None}
    if rng.random() < 0.2: node['placeholder'] = 'Search'
    if role == 'image' or rng.random() < 0.1: node['name'] = ''
    if rng.random() < 0.1: node['remade'] = True
    node['location'] = {'top': rng.randrange(0, 3000)}
    leaf = role in ('staticText', 'image', 'inlineTextBox') or depth > 3
    node['kids'] = [] if leaf else [made(rng, ids, depth + 1) for _ in range(rng.randrange(1 if depth < 2 else 0, 4))]
    return node


def read(model, loading=False, renumbered=0):
    """The tree the runtime is given of `model`: listed depth first, parsed from JSON. A frame's nodes are numbered anew by `renumbered`."""
    nodes = []
    def add(made_node, depth, in_frame):
        uid = made_node['id'] + (renumbered if in_frame else 0)
        node = {**{key: value for key, value in made_node.items() if key not in ('kids', 'id')}, 'ix': len(nodes), 'uid': uid, 'backendId': made_node['id'], 'depth': depth, 'childrenIx': []}
        nodes.append(node)
        for kid in made_node['kids']: node['childrenIx'].append(add(kid, depth + 1, in_frame or made_node['role'] == 'iframe'))
        return node['ix']
    add(model, 0, False)
    if loading: nodes[0]['docLoaded'] = False
    return json.loads(json.dumps({'nodes': nodes, 'focusIx': 0, 'sel': {}, 'url': 'http://x/', 't': 1, 'page': 1, 'viewport': {'clientHeight': 600}}))


def every(model):
    yield model
    for kid in model['kids']: yield from every(kid)


def edit(rng, model, ids):
    """`model` with one change of a random kind, and the kind."""
    model = copy.deepcopy(model)
    nodes = list(every(model)); holders = [n for n in nodes if n['kids']]
    node = rng.choice([rng.choice(nodes), nodes[0], nodes[-1]])
    kind = rng.choice(('name', 'state', 'selected', 'hidden', 'shown', 'click', 'placeholder', 'add', 'remove', 'move', 'reorder', 'cut', 'nothing', 'navigation'))
    if kind == 'name': node['name'] += ' more'
    elif kind == 'state': node['state'] = {**node['state'], rng.choice(('expanded', 'offscreen')): True}
    elif kind == 'selected': node['selected'] = not node.get('selected')
    elif kind in ('hidden', 'shown'):
        for each in every(node): each['ariaHidden'] = kind == 'hidden'
    elif kind == 'click':
        node['defaultActionVerb'] = None if node['defaultActionVerb'] else 'click'
    elif kind == 'placeholder': node['placeholder'] = node.get('placeholder', '') + '!'
    elif kind == 'add': node['kids'].insert(rng.randrange(len(node['kids']) + 1), made(rng, ids, 3))
    elif kind in ('remove', 'move', 'reorder', 'cut') and holders:
        holder = rng.choice(holders)
        if kind == 'remove': holder['kids'].pop(rng.randrange(len(holder['kids'])))
        elif kind == 'reorder': rng.shuffle(holder['kids'])
        elif kind == 'cut': del holder['kids'][len(holder['kids']) // 2:]
        else:
            moved = holder['kids'].pop(rng.randrange(len(holder['kids'])))
            rng.choice(list(every(model)))['kids'].append(moved)
    elif kind == 'navigation': model = made(rng, ids)
    return model, kind


def reads_of(seed):
    """The reads of one made page under random edits, one of them of a document still loading and one with its frames' nodes numbered anew."""
    rng, ids = random.Random(seed), iter(range(100, 10 ** 6))
    model, found = made(rng, ids), []
    for number in range(READS):
        found.append(read(model, loading=number == 3, renumbered=10 ** 6 if number >= 6 else 0))
        for _ in range(rng.randrange(1, 4)): model, _kind = edit(rng, model, ids)
    return found


def passes(reads):
    """What the predictor does of each read with the one before it (`Snapshots.on_snapshot`)."""
    read_again.keep_rendered_alone(None, reads[0])
    for before, snap in zip(reads, reads[1:]):
        read_again.keep_read_actions(before, snap)
        read_again.keep_read_words(before, snap)
        read_again.share_nodes(before, snap)
        trees.index_children(snap)
    return [snap['nodes'] for snap in reads]


@contextlib.contextmanager
def nothing_kept():
    with mock.patch.object(read_again, 'once', lambda snap, name, work_out: work_out()), mock.patch.object(read_again, 'once_for', lambda before, snap, name, work_out: work_out()): yield


@contextlib.contextmanager
def counted(log):
    """`log` gets the name of each fact as it is worked out."""
    real, real_for = read_again.once, read_again.once_for
    said = lambda name, work_out: lambda: (log.append(name), work_out())[1]
    with mock.patch.object(read_again, 'once', lambda snap, name, work_out: real(snap, name, said(name, work_out))), \
         mock.patch.object(read_again, 'once_for', lambda before, snap, name, work_out: real_for(before, snap, name, said(name, work_out))): yield


def pair():
    """Two reads of a page whose nodes each of the passes has something to say of."""
    held = lambda nodes: {'id': 1, 'role': 'rootWebArea', 'name': 'A page', 'state': {}, 'defaultActionVerb': None, 'kids': nodes}
    leaf = lambda ident, role, name, **extra: {'id': ident, 'role': role, 'name': name, 'state': {}, 'kids': [], 'defaultActionVerb': None, **extra}
    section = {'id': 2, 'role': 'section', 'name': 'News', 'state': {}, 'defaultActionVerb': None, 'kids': [leaf(3, 'staticText', 'one'), leaf(4, 'image', '')]}
    before = held([section, leaf(5, 'textField', 'Find', placeholder='old'), leaf(6, 'generic', 'x', defaultActionVerb='click')])
    after = copy.deepcopy(before)
    after['kids'][0]['kids'].append(leaf(7, 'staticText', 'two'))
    after['kids'][1]['placeholder'] = 'new'
    after['kids'][2]['defaultActionVerb'] = None
    return before, after


class SameAsWithNothingKept(unittest.TestCase):
    def test_random_edits_give_the_nodes_and_order_that_no_kept_fact_gives(self):
        marked = set()
        for seed in SEEDS:
            kept = passes(reads_of(seed))
            with nothing_kept(): bare = passes(reads_of(seed))
            self.assertEqual(kept, bare, f'seed {seed}')
            marked |= {flag for nodes in kept for node in nodes for flag in FLAGS if node.get(flag)}
        self.assertEqual(marked, set(FLAGS))      # each pass had something to say, so a wrong fact would show


class WorkedOutOnce(unittest.TestCase):
    def test_each_fact_is_worked_out_once_for_a_pair(self):
        before, after = pair()
        first, second, third, log = read(before), read(after), read(before), []
        with counted(log):
            read_again.keep_read_actions(first, second)
            read_again.keep_read_words(first, second)
            self.assertEqual(sorted(log), ['changed', 'fresh', 'held', 'held', 'places', 'places'])
            del log[:]
            read_again.keep_read_actions(second, third)
            read_again.keep_read_words(second, third)
        self.assertEqual(sorted(log), ['changed', 'fresh', 'held', 'places'])      # the tree that was the newer one keeps what is of it

    def test_the_facts_of_a_tree_move_with_it_to_the_list_that_holds_the_marks(self):
        before, after = pair()
        first, second = read(before), read(after)
        read_nodes = second['nodes']
        read_again.keep_read_words(first, second)
        self.assertIsNot(second['nodes'], read_nodes)
        self.assertIs(second[read_again.FACTS][0], second['nodes'])

    def test_facts_of_another_list_are_not_used(self):
        before, after = pair()
        first, second = read(before), read(after)
        read_again.rendered_again(first, second)
        same = dict(second, nodes=read(before)['nodes'])      # the tree copied, with other nodes: the copy has the key of the first
        self.assertEqual(read_again.rendered_again(first, same), set())
        self.assertEqual(read_again.changed_nodes(first, same), set())
        self.assertEqual(read_again.platform_places(same), read_again.platform_places(read(before)))

    def test_facts_of_a_pair_are_not_used_against_another_tree_before(self):
        before, after = pair()
        first, second = read(before), read(after)
        self.assertTrue(read_again.rendered_again(first, second))
        self.assertTrue(read_again.changed_nodes(first, second))
        self.assertEqual(read_again.rendered_again(read(after), second), set())
        self.assertEqual(read_again.changed_nodes(read(after), second), set())


class WhatIsKept(unittest.TestCase):
    def setUp(self):
        before, after = pair()
        self.first, self.second = read(before), read(after)
        read_again.keep_read_actions(self.first, self.second)
        read_again.keep_read_words(self.first, self.second)

    def bare(self): return {key: value for key, value in self.second.items() if key != read_again.FACTS}

    def test_a_page_holds_the_facts_of_one_tree_and_none_of_a_pair(self):
        self.assertNotIn(read_again.FACTS, self.first)
        self.assertEqual(sorted(self.second[read_again.FACTS][1]), ['held', 'places'])

    def test_a_copy_made_of_a_tree_lets_go_with_it(self):
        copied = dict(self.second, nodes=list(self.second['nodes']))      # as `with_expansion_as_before` copies a tree for its state
        read_again.keep_read_words(self.second, read(pair()[1]))
        self.assertFalse(copied[read_again.FACTS])

    def test_a_copy_with_other_nodes_that_is_read_against_takes_the_facts_of_the_first_with_it(self):
        named = dict(self.second, nodes=list(self.second['nodes']))      # as `name_the_focus` puts a copy in the tree's place
        shared = self.second[read_again.FACTS]
        read_again.keep_read_words(named, read(pair()[1]))
        self.assertFalse(shared)

    def test_a_walk_of_the_live_page_reads_against_a_copy_and_the_tree_it_copied_is_read_after(self):
        before, after = pair()
        first, walked, later = read(before), read(after), read(after)
        read_again.keep_read_words(read(before), first)
        walk = dict(first, rootedAt=1)      # `Predictor.queue_walk`: the same node list
        read_again.keep_read_words(walk, walked)
        read_again.keep_read_words(first, later)
        self.assertEqual(walked['nodes'], later['nodes'])
        self.assertEqual(sorted(later[read_again.FACTS][1]), ['held', 'places'])

    def test_the_passes_over_a_loading_tree_before_drop_what_was_kept(self):
        before, after = pair()
        first, second = read(before, loading=True), read(after)
        read_again.rendered_again(first, second)
        read_again.keep_read_words(first, second)
        self.assertNotIn(read_again.FACTS, first)
        self.assertEqual(sorted(second[read_again.FACTS][1]), ['held', 'places'])

    def test_the_key_is_not_in_the_digest_nor_in_what_the_sweeper_is_sent(self):
        self.assertIn(read_again.FACTS, self.second)
        self.assertEqual(trees.tree_digest(self.second), trees.tree_digest(self.bare()))
        written = io.StringIO()
        sweeper.Sweeper.send(types.SimpleNamespace(sent={}, child=types.SimpleNamespace(stdin=written)), 1, self.second)
        self.assertEqual(json.loads(written.getvalue())['snap'], self.bare())


class Checked(unittest.TestCase):
    def lines(self, spoil=False):
        before, after = pair()
        first, second = read(before), read(after)
        with tempfile.TemporaryDirectory() as folder, mock.patch.object(read_again, 'CHECK_FILE', os.path.join(folder, 'kept.jsonl')):
            if spoil: read_again.facts_of(second)['places'] = {}
            read_again.keep_read_words(first, second)
            return [json.loads(line) for line in pathlib.Path(folder, 'kept.jsonl').read_text(encoding='utf-8').splitlines()]

    def test_each_tree_is_one_line_that_says_nothing_differs(self):
        self.assertEqual(self.lines(), [{'nodes': 7, 'checked': ['changed', 'fresh', 'held', 'places'], 'differ': []}])

    def test_a_fact_that_is_not_what_the_trees_give_is_named(self):
        self.assertIn('places', self.lines(spoil=True)[0]['differ'])


class Transport(unittest.TestCase):
    """The reader sends the nodes that differ (`answer_lines`), and the runtime makes the list again (`_tree_of`)."""
    reader = types.SimpleNamespace(cost={}, mismatches=0, ax_found=0)

    def send(self, runtime, tree, before):
        *changed, last = page_reader.answer_lines(1, tree, before, self.reader)
        nodes = {ix: node for message in changed for ix, node in json.loads(page_reader.line_of(message))['nodes']}
        return page_reader.PageProcess._tree_of(runtime, last['count'], nodes), nodes

    def test_the_tree_made_again_is_the_tree_read_under_random_edits(self):
        for seed in SEEDS:
            runtime, before = types.SimpleNamespace(nodes=[]), []
            for snap in reads_of(seed):
                rebuilt, _ = self.send(runtime, snap, before)
                self.assertEqual(rebuilt, snap['nodes'], f'seed {seed}')
                before = snap['nodes']

    def test_an_empty_difference_and_a_reader_that_starts_again(self):
        snap, runtime = reads_of(1)[0], types.SimpleNamespace(nodes=[])
        self.send(runtime, snap, [])
        rebuilt, sent = self.send(runtime, snap, snap['nodes'])
        self.assertEqual((rebuilt, sent), (snap['nodes'], {}))
        rebuilt, sent = self.send(runtime, snap, [])      # a new reader has sent nothing
        self.assertEqual((rebuilt, len(sent)), (snap['nodes'], len(snap['nodes'])))


SCRIPT = """import json, sys
sys.path.insert(0, '.')
from predictor import read_again
from predictor.predictor import Predictor

def read(t, last_name):
    snap = dict(json.load(open(sys.argv[1])), sel=None, t=t, page=1)
    snap['nodes'][-1]['name'] = last_name
    return snap

predictor = Predictor(lambda record: None, sweeps=False)
for t, name in ((1000, 'Before'), (1100, 'After'), (1200, 'Later')): predictor.on_snapshot(read(t, name))
print(json.dumps([sorted(tree[read_again.FACTS][1]) if read_again.FACTS in tree else None for tree in predictor.pages[1].trees]))"""


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class ThroughThePredictor(unittest.TestCase):
    def test_only_the_newest_tree_of_a_page_holds_facts(self):
        out = subprocess.run([str(PYTHON), '-I', '-c', SCRIPT, os.path.join(HERE, 'fixtures', 'a11-770', 'nav-buttons', 'snapshot.json')], cwd=HERE, capture_output=True, text=True, timeout=300,
                             env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS)})
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        self.assertEqual(json.loads(out.stdout.splitlines()[-1]), [None, None, ['held', 'places']])


if __name__ == '__main__': unittest.main()
