"""A11-1004: an element a walk down from the top does not meet (`unmetFromTop`) is not in that walk's list. A page that draws a header only while it is scrolled shows it to the walk up from the end, and Control+Home
takes it away again before the walk down (18686). The key names, by sweep, the elements to leave out; the trees are the tests' own."""
import json, os, subprocess, sys, tempfile, types, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sweeper
from test_replay import DOWNLOADS, HAVE, PYTHON

NAMES = {'headings': 'heading', 'links': 'link'}
TOP = 101      # the uid of the element drawn only while the page is scrolled


def small_tree(**over):
    """A heading and a link drawn only while the page is scrolled, then one of each that is always there."""
    def made(ix, uid, role, name, kids=()): return {'ix': ix, 'uid': uid, 'role': role, 'name': name, 'childrenIx': list(kids), 'depth': min(ix, 1)}
    nodes = [made(0, 1, 'rootWebArea', 'Shop', (1, 2, 3, 4)), made(1, TOP, 'heading', 'Shop'), made(2, 102, 'link', 'Home'), made(3, 103, 'heading', 'Sale'), made(4, 104, 'link', 'Cart')]
    return {'nodes': nodes, 'focusIx': 0, **over}


class TheKey(unittest.TestCase):
    """The walks are stand-ins that list what the tree they are given has, each with the mark `forward` of the test."""
    def swept(self, snap, forward):
        def structure_sweep(walker, deadline, leaf_walks=False, plan=None):
            lists = {kind: [n['name'] for n in walker.snap['nodes'] if n['role'] == role] for kind, role in NAMES.items()}
            return lists, [{'type': role, 'forward': forward, 'prevStop': 'budget', 'nextStop': 'budget', 'prevStopPhrase': f"{len(walker.snap['nodes'])} nodes"} for role in NAMES.values()]
        walker = lambda doc, driver: types.SimpleNamespace(snap=doc.snap, perform=lambda key: None, actions=0, errors=[])
        modules = types.SimpleNamespace(driver=None, livepage=types.SimpleNamespace(LivePage=lambda session: types.SimpleNamespace(b=types.SimpleNamespace(), census=dict, snap=session.snap)),
                                        sweep=types.SimpleNamespace(Walker=walker, structure_sweep=structure_sweep, anchor_to_top=lambda walker: None, read_through=lambda walker, deadline: ([], 'end')))
        with mock.patch.object(sweeper, 'SweepSession', lambda snap: types.SimpleNamespace(snap=snap, refused=[])):
            found = sweeper.sweep_snapshot(snap, modules)
        return found['lists'], found['walks']

    def test_a_walk_from_the_top_lists_the_tree_without_the_elements(self):
        lists, walks = self.swept(small_tree(unmetFromTop={'heading': [TOP]}), 'fromTop')
        self.assertEqual(lists, {'headings': ['Sale'], 'links': ['Home', 'Cart']})
        self.assertEqual((walks['heading']['prevStopPhrase'], walks['link']['prevStopPhrase']), ('4 nodes', '5 nodes'))      # the mark comes with its list, and only that kind's

    def test_each_kind_loses_its_own(self):
        lists, _ = self.swept(small_tree(unmetFromTop={'heading': [TOP], 'link': [102]}), 'fromTop')
        self.assertEqual(lists, {'headings': ['Sale'], 'links': ['Cart']})

    def test_another_walk_meets_them(self):
        for forward in ('tail', 'fromHere'):
            lists, _ = self.swept(small_tree(unmetFromTop={'heading': [TOP]}), forward)
            self.assertEqual(lists['headings'], ['Shop', 'Sale'])

    def test_a_walk_from_the_top_meets_what_a_walk_up_does_not(self):
        lists, _ = self.swept(small_tree(unmetWalkingUp={'heading': [TOP]}), 'fromTop')
        self.assertEqual(lists['headings'], ['Shop', 'Sale'])

    def test_without_the_key_the_sweep_is_as_it_was(self):
        self.assertEqual(self.swept(small_tree(), 'fromTop'), self.swept(small_tree(unmetFromTop={}), 'fromTop'))
        self.assertEqual(self.swept(small_tree(), 'fromTop')[0], {'headings': ['Shop', 'Sale'], 'links': ['Home', 'Cart']})


HEADINGS = [f'Part {n}' for n in range(1, 8)]


def long_page(**over):
    """A paragraph, a heading drawn only while the page is scrolled (uid `TOP`), then seven headings. The first says what that one says, as a page's two headers do."""
    named = [('paragraph', 'Intro'), ('heading', HEADINGS[0]), *(('heading', name) for name in HEADINGS)]
    nodes = [{'ix': 0, 'uid': 1, 'role': 'rootWebArea', 'htmlTag': '#document', 'name': 'Shop', 'childrenIx': [], 'depth': 0, 'docLoaded': True, 'docUrl': 'http://shop.test/', 'state': {}}]
    for place, (role, name) in enumerate(named):
        ix, uid = len(nodes), TOP if place == 1 else 200 + place
        nodes[0]['childrenIx'].append(ix)
        nodes += [{'ix': ix, 'uid': uid, 'role': role, 'htmlTag': 'h2' if role == 'heading' else 'p', 'name': '', 'display': 'block', 'childrenIx': [ix + 1], 'indexInParent': place, 'depth': 1, 'state': {}},
                  {'ix': ix + 1, 'uid': uid + 100, 'role': 'staticText', 'htmlTag': '', 'name': name, 'childrenIx': [], 'indexInParent': 0, 'depth': 2, 'state': {}}]
    return {'nodes': nodes, 'focusIx': 0, 'sel': None, 'url': 'http://shop.test/', 't': 0, **over}


SWEEP = '''import json, sys
sys.path.insert(0, sys.argv[1])
import sweeper
from predictor import nvda as predictor_nvda
nvda = predictor_nvda.boot_nvda()
trees = json.load(sys.stdin)      # not this module's: the bundle's Python has no unittest
print(json.dumps([sweeper.sweep_snapshot(tree, nvda)['planned']['lists']['headings'] for tree in trees]))'''


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class TheWalkUnderAStepPlan(unittest.TestCase):
    """NVDA's own walk, three steps up from the end and three down from the top: a step spent on the scrolled header is one heading fewer at the end of the walk down."""
    def test_the_walk_from_the_top_reaches_one_heading_further(self):
        with tempfile.TemporaryDirectory() as folder:
            plans = os.path.join(folder, 'plans.json')
            with open(plans, 'w', encoding='utf-8') as f: json.dump({'http://shop.test/': {'caps': {'heading': 3}, 'forward': {'heading': 'fromTop'}}}, f)
            out = subprocess.run([str(PYTHON), '-I', '-c', SWEEP, HERE], input=json.dumps([long_page(), long_page(unmetFromTop={'heading': [TOP]})]), capture_output=True, text=True, timeout=300, env={**os.environ, 'EMU_DOWNLOADS': str(DOWNLOADS), sweeper.PLANS_FILE: plans})
        self.assertEqual(out.returncode, 0, out.stderr[-2000:])
        before, after = json.loads(out.stdout.splitlines()[-1])
        self.assertEqual((len(before), len(after)), (5, 6))
        self.assertEqual(set(after) - set(before), {'Part 3, heading'})


if __name__ == '__main__': unittest.main()
