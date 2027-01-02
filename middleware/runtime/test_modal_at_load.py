"""A11-614: a page whose consent notice is a modal dialog already open at the first read is a dialog alone in every tree (Chromium leaves everything outside an open modal out of its accessibility tree), and the fleet's NVDA
reads only that dialog (results/round-2-causes/a11-614-modal-at-load.md). The runtime's sweep of such a tree listed nothing, though its census counted the dialog's heading and links, and the report called that a failure.

NVDA gives a web dialog a browse-mode buffer of its own, rooted at the dialog (`WebDialog`); the sweep of a tree that is a dialog alone is made from the dialog, so that its heading, links and buttons are listed.
`fixtures/modal-at-load/modal-at-load.jsonl.gz` is a Chromium 160.0.8195.19 (Playwright 1.66.0's) reading of `modal-at-load.html`, made up for this, whose notice is open before its page has loaded: the runtime's one tree is the notice alone,
shaped as ryanair's is (1 heading, 2 links in a paragraph, 3 buttons). The rooting is tested without NVDA with stand-ins; the last test replays the recording through NVDA itself and is skipped without it."""
import os, sys, types, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sweeper
from predictor import modals, nvda, trees
from predictor.predictor import Predictor
from test_empty_load_sweep import notice, page, snapshot
from test_node_loss import StandInNvda, node
from test_replay import HAVE, replay_file

FIXTURE = os.path.join(HERE, 'fixtures', 'modal-at-load', 'modal-at-load.jsonl.gz')


def deepened(snap):
    """`snap` as the runtime reads a tree: every node has the depth it has in the tree (the dump lists them depth first), and, as the sweeper's process is sent it, none of the lookups `index_children` makes."""
    depth = {0: 0}
    for n in snap['nodes']:
        for kid in n.get('childrenIx', []): depth[kid] = depth[n['ix']] + 1
    return dict(snap, nodes=[dict(n, depth=depth[n['ix']]) for n in snap['nodes']])


def read_for_a_sweep(snap):
    """What `sweeper.sweep_snapshot` gives the emulator's page to read: the nodes of `session.dump()`."""
    seen = []
    class Doc:
        def __init__(self, session): seen.append(session.dump()); self.b = types.SimpleNamespace()
        def census(self): return {}
    modules = types.SimpleNamespace(livepage=types.SimpleNamespace(LivePage=Doc), driver=None,
                                    sweep=types.SimpleNamespace(Walker=lambda doc, driver: types.SimpleNamespace(perform=lambda key: None, actions=0, errors=[]), structure_sweep=lambda walker, deadline, leaf_walks=False: ({}, []), anchor_to_top=lambda walker: None, read_through=lambda walker, deadline: ([], 'repeatBottom')))
    sweeper.sweep_snapshot(snap, modules)
    return seen[0][0]


class TheSweepOfADialogAlone(unittest.TestCase):
    def test_a_tree_that_is_a_dialog_alone_is_read_from_the_dialog(self):
        nodes = read_for_a_sweep(deepened(notice(1)))
        self.assertEqual([(n['role'], n['depth']) for n in nodes], [('dialog', 0), ('heading', 1), ('link', 1), ('button', 1)])
        self.assertEqual(nodes[0]['name'], 'Cookie settings')

    def test_the_dialog_has_no_address_so_no_link_in_it_is_same_page(self):
        self.assertEqual(read_for_a_sweep(deepened(notice(1)))[0]['url'], '')

    def test_what_is_in_a_dialog_keeps_its_order_and_its_depths_below_it(self):
        snap = snapshot([node(0, 'rootWebArea', 'Savings', childrenIx=[1]), node(1, 'dialog', 'Notice', childrenIx=[2, 5]), node(2, 'paragraph', 'We use cookies.', childrenIx=[3, 4]),
                         node(3, 'staticText', 'We use '), node(4, 'link', 'More'), node(5, 'button', 'Accept')], 1)
        self.assertEqual([(n['name'], n['depth']) for n in read_for_a_sweep(deepened(snap))], [('Notice', 0), ('We use cookies.', 1), ('We use ', 2), ('More', 2), ('Accept', 1)])

    def test_an_alert_dialog_is_read_from_as_well(self):
        snap = notice(1); snap['nodes'][1]['role'] = 'alertDialog'
        self.assertEqual(read_for_a_sweep(deepened(snap))[0]['role'], 'alertDialog')

    def test_a_dialog_beside_the_content_of_a_page_is_read_with_the_document_as_its_root(self):
        snap = page(1, links=3); snap['nodes'].append(node(len(snap['nodes']), 'dialog', 'Cookies')); snap['nodes'][0]['childrenIx'].append(len(snap['nodes']) - 1)
        nodes = read_for_a_sweep(deepened(snap))
        self.assertEqual((nodes[0]['role'], len(nodes), nodes[-1]['role']), ('rootWebArea', len(snap['nodes']), 'dialog'))

    def test_a_page_without_a_dialog_is_read_as_it_was(self):
        snap = deepened(page(1, links=3))
        self.assertEqual(read_for_a_sweep(snap), [dict(snap['nodes'][0], url='http://x/'), *snap['nodes'][1:]])

    def test_the_speech_of_a_page_is_made_from_its_document_though_it_is_a_dialog_alone(self):
        nodes, _ = nvda.SnapshotSession(deepened(notice(1))).dump()
        self.assertEqual([n['role'] for n in nodes], ['rootWebArea', 'dialog', 'heading', 'link', 'button'])

    def test_a_tree_the_lookups_were_made_for_is_a_dialog_alone_as_one_without_them_is(self):
        snap = deepened(notice(1)); indexed = trees.index_children(dict(snap))
        self.assertEqual((modals.behind_a_modal_dialog(snap), modals.behind_a_modal_dialog(indexed)), (True, True))
        page_ = deepened(page(1, links=3))
        self.assertEqual((modals.behind_a_modal_dialog(page_), modals.behind_a_modal_dialog(trees.index_children(dict(page_)))), (False, False))


class ThePredictionOfADialogAlone(StandInNvda):
    def setUp(self):
        super().setUp()
        self.records = []
        self.predictor = Predictor(self.records.append)

    def test_a_load_of_a_page_that_was_a_dialog_from_its_first_tree_is_not_told_to_be_nearly_empty(self):
        """A notice with one link lists one item, which is next to nothing (NEAR_EMPTY_ITEMS) of a page: it was told so before NVDA was found to read only the dialog."""
        one_link = lambda t: snapshot([node(0, 'rootWebArea', 'Savings', childrenIx=[1], docLoaded=True), node(1, 'dialog', 'Cookie settings', childrenIx=[2]), node(2, 'link', 'More about cookies')], t)
        for t in (1, 2): self.predictor.on_snapshot(one_link(t))
        self.predictor.finish()
        (load,) = [r for r in self.records if r['kind'] == 'sweep']
        self.assertNotIn('nearlyEmpty', load)
        self.assertEqual((load['tree']['dialogOnly'], load['lists']), (True, {'headings': [], 'links': ['More about cookies']}))

    def test_a_large_page_that_lists_nothing_is_still_told_to_be_nearly_empty(self):
        prose = snapshot([node(0, 'rootWebArea', 'Notes', childrenIx=list(range(1, 61))), *[node(ix, 'paragraph', f'Paragraph {ix}') for ix in range(1, 61)]], 1)
        self.predictor.on_snapshot(prose); self.predictor.finish()
        (load,) = [r for r in self.records if r['kind'] == 'sweep']
        self.assertEqual(load['nearlyEmpty'], {'treeNodes': 61})


class TheRecordedSessionThroughNvda(unittest.TestCase):
    """ryanair's shape, from a made-up page: a notice that is a modal dialog before the page has loaded."""
    @classmethod
    def setUpClass(cls):
        if not HAVE: raise unittest.SkipTest("needs the emulator's virtualenv and NVDA's source (setup.sh)")
        cls.load = next(r for r in replay_file(FIXTURE)['records'] if r['kind'] == 'sweep' and r['trigger'] == 'load')

    def test_the_load_sweep_lists_the_notice_s_heading_links_and_buttons(self):
        self.assertEqual([self.load['counts'][k] for k in ('headings', 'links', 'formFields')], [1, 2, 3])
        self.assertEqual(self.load['lists']['headings'], ['Your privacy, heading, level 2'])
        self.assertEqual(sorted(self.load['lists']['links']), ['Privacy notice, link', 'file settings, link'])
        self.assertEqual(self.load['lists']['formFields'], ['No thanks, button', 'Yes, I agree, button', 'Choose, button'])      # back from the end of the page, as the fleet's form field sweep walks (A11-738)

    def test_its_census_is_the_notice_s_too(self):
        self.assertEqual(self.load['census'], {'heading': 1, 'link': 2, 'graphic': 0, 'landmark': 0, 'formField': 3, 'list': 0})

    def test_it_is_a_dialog_alone_in_its_one_tree_and_is_not_told_to_be_nearly_empty(self):
        self.assertTrue(self.load['tree']['dialogOnly'])
        self.assertTrue(self.load['fullest']['dialogOnly'])
        self.assertNotIn('nearlyEmpty', self.load)
        self.assertNotIn('retried', self.load)


if __name__ == '__main__': unittest.main()
