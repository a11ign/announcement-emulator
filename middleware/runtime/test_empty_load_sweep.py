"""A11-606: the `load` sweep of a page came back empty, mostly on macOS (nationwide.co.uk, amtrak.com, ryanair.com in round two: 634 units).

The cause: Chromium leaves every node outside an open modal dialog (`showModal()`) out of its accessibility tree (DevTools' `activeModalDialog`), so a page whose consent notice opens after its first tree is read as the notice alone
from then on. The runtime swept a state from the last tree it had read, and that was the notice's: one heading and one link in the census, nothing in the lists, while the sweep of the first tree (the page's `dialog`
sweep, which came first) listed dozens.

`fixtures/empty-load-sweep/modal-after-load.jsonl.gz` is a Chromium 160.0.8195.19 (Playwright 1.66.0's) reading of `modal-after-load.html`, made up for this: 80 nodes, then the notice alone, 17. The scheduling is tested without NVDA,
with the stand-ins of test_node_loss.py; the last test replays the recording through NVDA itself and is skipped without it."""
import os, sys, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import replay
from predictor import modals
from predictor import sweeps as predictor_sweeps
from predictor.predictor import Predictor
from test_node_loss import StandInNvda, node
from test_replay import HAVE, replay_file
from test_sweeper import WithASweeper

FIXTURE = os.path.join(HERE, 'fixtures', 'empty-load-sweep', 'modal-after-load.jsonl.gz')


def snapshot(nodes, t, url='http://x/', **extra): return {'nodes': nodes, 'focusIx': 0, 'sel': {}, 'url': url, 't': t, 'page': 1, 'seq': t, 'why': ['mutation'], **extra}
def root(kids, url='http://x/'): return node(0, 'rootWebArea', 'Savings', childrenIx=kids, docLoaded=True, docUrl=url)


def page(t, links=60, headings=2):
    """A page with content: `headings` headings and `links` links, which is more than PAGE_CONTENT_NODES nodes."""
    kinds = [('heading', f'Section {n}') for n in range(headings)] + [('link', f'Link {n}') for n in range(links)]
    return snapshot([root(list(range(1, len(kinds) + 1))), *[node(ix, role, name) for ix, (role, name) in enumerate(kinds, 1)]], t)


def notice(t):
    """What Chromium leaves of that page once a modal dialog is open: the dialog, and what is in it."""
    return snapshot([root([1]), node(1, 'dialog', 'Cookie settings', childrenIx=[2, 3, 4]), node(2, 'heading', 'Cookies'), node(3, 'link', 'More about cookies'), node(4, 'button', 'Accept all')], t)


def prose(t, paragraphs=60):
    """A page with content and nothing a sweep lists."""
    return snapshot([root(list(range(1, paragraphs + 1))), *[node(ix, 'paragraph', f'Paragraph {ix}') for ix in range(1, paragraphs + 1)]], t)


def stub(t, url='http://x/'):
    """A tree of the page as it is when nearly nothing of it has been drawn: the document and one link."""
    return snapshot([root([1], url), node(1, 'link', 'Skip to content')], t, url)


class TheRecordedSession(StandInNvda):
    def setUp(self):
        super().setUp()
        records, self.stats = replay.replay(FIXTURE)
        self.sweeps = {r['trigger']: r for r in records if r['kind'] == 'sweep'}

    def test_the_load_sweep_is_of_the_notice_that_opened_700_ms_after_the_page(self):
        load = self.sweeps['load']      # inside the window the fleet's NVDA reads in (A11-686)
        self.assertEqual((load['lists']['links'], load['lists']['headings']), (['More about cookies'], ['Cookies']))

    def test_it_is_the_notice_s_tree_that_was_swept_and_nothing_was_retried_or_flagged(self):
        load = self.sweeps['load']
        self.assertEqual((load['tree']['nodes'], load['tree']['seq'], load['tree']['dialogOnly'], 'retried' in load, 'nearlyEmpty' in load), (17, 3, True, False, False))

    def test_the_record_says_which_trees_the_state_had_and_how_long_after_the_page_the_notice_opened(self):
        load = self.sweeps['load']
        self.assertEqual((load['trees'], load['endedBy']), (3, 'finish'))
        self.assertEqual((load['fullest']['nodes'], load['fullest']['seq']), (80, 1))
        self.assertNotIn('last', load)      # the last tree is the one swept
        self.assertEqual(load['noticeAfterMs'], load['tree']['t'] - load['fullest']['t'])
        self.assertTrue(600 <= load['noticeAfterMs'] <= 800)

    def test_the_dialog_sweep_is_still_of_the_notice(self):
        dialog = self.sweeps['dialog']
        self.assertEqual((dialog['lists']['links'], dialog['lists']['headings']), (['More about cookies'], ['Cookies']))

    def test_a_dialog_has_no_state_to_tell_of_but_its_tree(self):
        dialog = self.sweeps['dialog']
        self.assertEqual(dialog['tree']['nodes'], 17)
        for state_field in ('fullest', 'trees', 'endedBy', 'last'): self.assertNotIn(state_field, dialog)


class TheTreeOfAState(StandInNvda):
    def setUp(self):
        super().setUp()
        self.records = []
        self.predictor = Predictor(self.records.append)

    def see(self, *snapshots):
        for snap in snapshots: self.predictor.on_snapshot(snap)

    def sweeps(self, trigger='load'): return [r for r in self.records if r['kind'] == 'sweep' and r['trigger'] == trigger]

    def loaded(self, *snapshots):
        self.see(*snapshots); self.predictor.finish()
        return self.sweeps()[0]

    def test_a_modal_dialog_that_opens_after_the_fleet_reads_does_not_replace_its_tree(self):
        past = modals.NOTICE_BEFORE_THE_READ_MS + 1
        load = self.loaded(page(1), notice(past + 1), notice(past + 2))
        self.assertEqual(len(load['lists']['links']), 60)
        self.assertEqual(load['tree']['seq'], 1)
        self.assertNotIn('noticeAfterMs', load)

    def test_a_modal_dialog_that_opens_within_the_fleet_s_read_is_the_load(self):
        load = self.loaded(page(1), notice(2000))
        self.assertEqual(load['lists']['links'], ['More about cookies'])
        self.assertEqual((load['tree']['seq'], load['noticeAfterMs']), (2000, 1999))
        self.assertEqual(load['fullest']['nodes'], 63)

    def test_a_modal_dialog_exactly_at_the_window_is_the_load(self):
        load = self.loaded(page(1), notice(1 + modals.NOTICE_BEFORE_THE_READ_MS))
        self.assertEqual(load['lists']['links'], ['More about cookies'])
        self.assertEqual(load['noticeAfterMs'], modals.NOTICE_BEFORE_THE_READ_MS)

    def test_a_modal_dialog_one_ms_past_the_window_is_not(self):
        load = self.loaded(page(1), notice(2 + modals.NOTICE_BEFORE_THE_READ_MS))
        self.assertEqual(len(load['lists']['links']), 60)
        self.assertNotIn('noticeAfterMs', load)

    def test_a_notice_that_lists_one_item_is_not_retried_back_to_the_page(self):
        thin = snapshot([root([1]), node(1, 'dialog', 'Notice', childrenIx=[2]), node(2, 'link', 'OK')], 2000)
        load = self.loaded(page(1), thin)
        self.assertEqual(load['lists']['links'], ['OK'])
        self.assertEqual(load['noticeAfterMs'], 1999)
        self.assertNotIn('retried', load); self.assertNotIn('nearlyEmpty', load)

    def test_a_route_s_notice_within_the_window_is_held_as_it_was(self):
        self.see(page(1)); self.see({**page(2, links=61), 'nodes': [root(list(range(1, 62)), 'http://x/b'), *page(2, links=61)['nodes'][1:]], 'url': 'http://x/b'})
        self.see({**notice(3), 'nodes': [root([1], 'http://x/b'), *notice(3)['nodes'][1:]], 'url': 'http://x/b'}); self.predictor.finish()
        route = self.sweeps('route')[0]
        self.assertEqual(len(route['lists']['links']), 61)
        self.assertNotIn('noticeAfterMs', route)

    def test_a_page_that_is_a_dialog_from_its_first_tree_has_no_notice_after_it(self):
        self.assertNotIn('noticeAfterMs', self.loaded(notice(1), notice(2)))

    def test_a_page_that_is_only_a_dialog_is_swept_from_it(self):
        load = self.loaded(notice(1), notice(2))
        self.assertEqual(load['lists']['links'], ['More about cookies'])

    def test_a_dialog_that_is_the_whole_page_after_a_tree_with_nothing_drawn_is_swept(self):
        load = self.loaded(stub(1), notice(2))
        self.assertEqual(load['lists']['links'], ['More about cookies'])

    def test_a_tree_after_the_dialog_is_closed_is_the_state_s_again(self):
        load = self.loaded(page(1), notice(2), page(3, links=61))
        self.assertEqual(len(load['lists']['links']), 61)

    def test_a_page_that_has_less_without_a_dialog_is_swept_as_it_is_last(self):
        load = self.loaded(page(1), page(2, links=3))
        self.assertEqual(len(load['lists']['links']), 3)
        self.assertNotIn('retried', load)

    def test_what_ended_a_state_is_told(self):
        self.see(page(1)); self.see({**page(2), 'nodes': [root([1], 'http://x/b'), node(1, 'link', 'Law')], 'url': 'http://x/b'})      # a route
        self.predictor.settle_states(2e12)      # and the quiet after it
        self.see(snapshot([node(0, 'rootWebArea', 'Courses', childrenIx=[], docLoaded=True, docUrl='http://x/c', uid=99), node(1, 'link', 'Next')], 4, 'http://x/c'))      # a new document
        self.predictor.restart()
        self.see(page(5)); self.predictor.finish()
        self.assertEqual([(r['trigger'], r['endedBy']) for r in self.records if r['kind'] == 'sweep'], [('load', 'route'), ('route', 'quiet'), ('load', 'restart'), ('load', 'finish')])


class TheNetForAnEmptySweep(StandInNvda):
    def setUp(self):
        super().setUp()
        self.records = []
        self.predictor = Predictor(self.records.append)

    def loaded(self, *snapshots):
        for snap in snapshots: self.predictor.on_snapshot(snap)
        self.predictor.finish()
        return [r for r in self.records if r['kind'] == 'sweep']

    def test_a_state_whose_last_tree_has_nothing_gets_its_load_from_the_fullest(self):
        """A tree read as the page goes away, or before it is drawn, is not the page."""
        (load,) = self.loaded(page(1, links=200), stub(2))
        self.assertEqual(len(load['lists']['links']), 200)
        self.assertEqual(len(self.walks), 2)      # the stub and then the page, and one record

    def test_and_says_that_it_did_and_of_what(self):
        (load,) = self.loaded(page(1, links=200), stub(2))
        self.assertEqual(load['tree']['seq'], 1)
        self.assertEqual(load['retried'], {'sweptNodes': 2, 'treeNodes': 203})
        self.assertNotIn('nearlyEmpty', load)

    def test_a_page_that_was_a_modal_dialog_from_the_first_tree_is_not_told_to_be_nearly_empty(self):
        """NVDA reads only the dialog (A11-614): a dialog with nothing a sweep lists in it lists nothing, and that is the reading."""
        words = lambda t: snapshot([root([1]), node(1, 'dialog', 'Cookie settings', childrenIx=[2]), node(2, 'paragraph', 'We use cookies')], t)
        (load,) = self.loaded(words(1), words(2))      # a notice open before the first tree was read: no tree has the page, and the tree is far under PAGE_CONTENT_NODES
        self.assertEqual(sum(len(kind) for kind in load['lists'].values()), 0)
        self.assertNotIn('nearlyEmpty', load)
        self.assertEqual(load['tree']['dialogOnly'], True)
        self.assertNotIn('retried', load)

    def test_a_small_page_that_is_not_a_dialog_is_not_told_so(self):
        (load,) = self.loaded(stub(1), stub(2))
        self.assertNotIn('nearlyEmpty', load)

    def test_the_fullest_tree_is_not_held_once_its_sweep_is_told(self):
        self.loaded(page(1, links=200), page(2, links=199))
        self.assertEqual([walk.fullest for page_ in self.predictor.pages.values() for walk in page_.swept.values()], [None])

    def test_a_state_whose_only_tree_has_nothing_is_told_so(self):
        (load,) = self.loaded(prose(1), prose(2))
        self.assertEqual((load['nearlyEmpty'], 'retried' in load), ({'treeNodes': 61}, False))
        self.assertEqual(len(self.walks), 1)

    def test_a_retry_that_finds_nothing_either_is_told_so(self):
        (load,) = self.loaded(prose(1, paragraphs=80), stub(2))
        self.assertEqual((load['tree']['seq'], load['retried']['treeNodes'], load['nearlyEmpty']), (1, 81, {'treeNodes': 81}))
        self.assertEqual(len(self.walks), 2)

    def test_a_small_page_is_neither_retried_nor_told_to_be_empty(self):
        (load,) = self.loaded(page(1, links=1, headings=0), stub(2))
        self.assertEqual(load['lists']['links'], ['Skip to content'])
        self.assertEqual(('retried' in load, 'nearlyEmpty' in load), (False, False))

    def test_a_page_of_a_few_nodes_is_not_told_to_be_empty(self):
        (load,) = self.loaded(stub(1))
        self.assertEqual(('retried' in load, 'nearlyEmpty' in load), (False, False))

    def test_a_blank_page_is_not_swept_at_all(self):
        self.assertEqual(self.loaded(snapshot([root([])], 1)), [])

    def test_a_page_with_content_that_lists_two_items_is_not_empty(self):
        (load,) = self.loaded(page(1, links=1, headings=60), page(2, links=1, headings=1))
        self.assertEqual(sum(len(kind) for kind in load['lists'].values()), 2)
        self.assertEqual(('retried' in load, 'nearlyEmpty' in load), (False, False))

    def test_the_retry_is_not_refused_by_the_bound_of_later_states(self):
        with mock.patch.object(predictor_sweeps, 'PAGE_SWEEP_LIMIT', 0):
            (load,) = self.loaded(page(1, links=200), stub(2))
        self.assertEqual((len(load['lists']['links']), 'retried' in load), (200, True))

    def test_a_dialog_walk_is_not_retried(self):
        """A walk that a dialog asked for is of the tree it asked for: the load shares it, and the dialog's record is not made over another tree."""
        self.predictor.on_page_event({'e': 'observe', 't': 1, 'url': 'http://x/', 'pageUrl': 'http://x/', 'dialogs': [{'tag': 'div', 'id': 'banner', 'names': ['Cookies']}], 'errors': []})
        full = page(1, links=200); full['nodes'].append(node(len(full['nodes']), 'dialog', 'Cookies')); full['nodes'][0]['childrenIx'].append(len(full['nodes']) - 1)
        self.predictor.on_snapshot(full); self.predictor.run_sweep()
        sweeps = self.loaded(stub(2))
        self.assertEqual([(r['trigger'], r['tree']['seq'], 'retried' in r) for r in sweeps], [('dialog', 1, False), ('load', 1, True)])      # the fullest tree is the one the dialog's walk was of, and the load takes that walk
        self.assertEqual(len(self.walks), 2)      # the stub's, and the page's once


class TheNetThroughTheSweeper(WithASweeper):
    """A result that comes from the sweeper's process (`on_swept`) is retried as one made here is."""
    def links_only(self):
        child = self.child_source = (
            "import json, sys\nfor line in sys.stdin:\n    asked = json.loads(line)\n"
            "    found = {'lists': {'links': [n['name'] for n in asked['snap']['nodes'] if n['role'] == 'link']}, 'counts': {}, 'census': {}, 'keys': 0, 'errors': [], 'stops': {}, 'walks': {}, 'notDelivered': 0, 'ms': 7}\n"
            "    print(json.dumps({'id': asked['id'], 'found': found}), flush=True)\n")
        return [sys.executable, '-c', child]

    def test_a_load_that_found_nothing_is_swept_again_over_the_fullest_tree(self):
        self.predictor_with(self.links_only())
        for snap in (page(1, links=200), stub(2)): self.see(snap)
        stats = self.predictor.finish()
        loads = [r for r in self.records if r['kind'] == 'sweep']
        self.assertEqual([(r['trigger'], len(r['lists']['links']), r['tree']['seq'], r['retried']['sweptNodes']) for r in loads], [('load', 200, 1, 2)])
        self.assertEqual((len(stats['sweepMs']), stats['failedSweeps']), (2, 0))      # both sweeps were made, and only the second is told


class TheNetWhenTheSecondSweepIsNotMade(WithASweeper):
    def test_what_the_first_sweep_found_is_told(self):
        child = ("import json, sys\nfor line in sys.stdin:\n    asked = json.loads(line)\n"
                 "    if asked['id'] > 1: print(json.dumps({'id': asked['id'], 'error': 'boom'}), flush=True); continue\n"
                 "    found = {'lists': {'links': [n['name'] for n in asked['snap']['nodes'] if n['role'] == 'link']}, 'counts': {}, 'census': {}, 'keys': 0, 'errors': [], 'stops': {}, 'walks': {}, 'notDelivered': 0, 'ms': 7}\n"
                 "    print(json.dumps({'id': asked['id'], 'found': found}), flush=True)\n")
        self.predictor_with([sys.executable, '-c', child])
        for snap in (page(1, links=200), stub(2)): self.see(snap)
        self.predictor.finish()
        loads = [r for r in self.records if r['kind'] == 'sweep']
        self.assertEqual([(r['trigger'], r['lists']['links'], r['tree']['seq'], 'retried' in r) for r in loads], [('load', ['Skip to content'], 2, False)])
        self.assertEqual([r for r in self.records if r['kind'] == 'sweep-skipped'], [])


class TheRecordedSessionThroughNvda(unittest.TestCase):
    @unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
    def test_the_load_sweep_lists_the_notice_that_opened_700_ms_after_the_page(self):
        sweeps = {r['trigger']: r for r in replay_file(FIXTURE)['records'] if r['kind'] == 'sweep'}
        self.assertEqual(sweeps['load']['census'], {'heading': 1, 'link': 1, 'graphic': 0, 'landmark': 0, 'formField': 2, 'list': 0})      # the fleet's NVDA reads the notice alone (A11-686)
        self.assertEqual(sweeps['load']['lists']['headings'], ['Cookies, heading, level 2'])
        self.assertEqual(sweeps['load']['lists']['formFields'], ['Accept all, button', 'Reject all, button'])
        self.assertEqual(sweeps['load']['noticeAfterMs'], 703)
        self.assertEqual(sweeps['dialog']['lists']['headings'], ['Cookies, heading, level 2'])      # the notice alone: NVDA lists a dialog that is the whole page from the dialog (A11-614), as the census counts it
        self.assertEqual(sweeps['dialog']['lists']['links'], ['More about cookies, link'])
        self.assertEqual(sweeps['dialog']['lists']['formFields'], ['Accept all, button', 'Reject all, button'])
        self.assertNotIn('nearlyEmpty', sweeps['load'])


if __name__ == '__main__': unittest.main()
