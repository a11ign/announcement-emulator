"""A11-582: a page with a dialog open as it loads (a cookie banner) had no `load` sweep. The dialog's sweep was scheduled first, over the same tree, and the load's was dropped as already made, so a reader of the `load`
sweep found no heading, link, landmark, form field, graphic or list on the page (261 of the units of one page in agreement round 1, named `conversion: node` although the tree held every one).

`fixtures/node-loss/open-dialog.jsonl.gz` is a recorded session of the sample suite's `misses/open-dialog` page. The scheduling is tested without NVDA, with stand-ins for the modules `Predictor` imports, so that these
tests run wherever the others do; the last one replays the recording through NVDA itself and is skipped without it."""
import os, sys, types, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import replay
from predictor import sweeps as predictor_sweeps
from predictor.predictor import Predictor
from test_replay import HAVE, replay_file

FIXTURE = os.path.join(HERE, 'fixtures', 'node-loss', 'open-dialog.jsonl.gz')
LINKS = ['Example college', 'Home', 'Courses', 'Law', 'Legal history']
HEADINGS = ['Taught courses', 'Law']


class StandInNvda(unittest.TestCase):
    """`Predictor` with the modules that boot and drive NVDA replaced: nothing is said, and a sweep lists the headings and links of the tree it walked, by name."""
    def setUp(self):
        self.walks = []

        def names(snap, role): return [n['name'] for n in snap['nodes'] if n['role'] == role]
        def structure_sweep(walker, deadline, leaf_walks=False):
            self.walks.append(walker.snap)
            return {'headings': names(walker.snap, 'heading'), 'links': names(walker.snap, 'link')}, []

        modules = {'boot': types.SimpleNamespace(FAKE_APP_MODULE=types.SimpleNamespace()),
                   'driver': types.SimpleNamespace(SPY=types.SimpleNamespace(sequences=[]), _flush=lambda: None),
                   'live': mock.MagicMock(),
                   'livepage': types.SimpleNamespace(LivePage=lambda session: types.SimpleNamespace(b=types.SimpleNamespace(), census=dict, snap=session.snap)),
                   'sweep': types.SimpleNamespace(Walker=lambda doc, driver: types.SimpleNamespace(snap=doc.snap, perform=lambda key: None, actions=0, errors=[]), structure_sweep=structure_sweep, anchor_to_top=lambda walker: None, read_through=lambda walker, deadline: ([], 'repeatBottom'))}
        patch = mock.patch.dict(sys.modules, modules); patch.start(); self.addCleanup(patch.stop)


class TheRecordedSession(StandInNvda):
    def setUp(self):
        super().setUp()
        records, self.stats = replay.replay(FIXTURE)
        self.sweeps = {r['trigger']: r for r in records if r['kind'] == 'sweep'}

    def test_the_load_of_a_page_with_a_dialog_open_is_swept_under_its_own_name(self):
        self.assertEqual(sorted(self.sweeps), ['dialog', 'load'])
        self.assertEqual(self.sweeps['load']['lists'], {'headings': HEADINGS, 'links': LINKS})

    def test_the_tree_is_walked_once_for_both_and_counted_once(self):
        self.assertEqual(len(self.walks), 1)
        self.assertEqual(len(self.stats['sweepMs']), 1)
        self.assertEqual(self.sweeps['load']['ms'], 0)


def node(ix, role, name='', **extra): return {'ix': ix, 'uid': ix, 'role': role, 'name': name, 'childrenIx': [], 'state': {}, **extra}


def tree(t, url='http://x/', link='Law', dialog=True):
    nodes = [node(0, 'rootWebArea', 'Courses', childrenIx=[1, 2], docLoaded=True, docUrl=url), node(1, 'link', link), node(2, 'dialog' if dialog else 'genericContainer')]
    return {'nodes': nodes, 'focusIx': 0, 'sel': {}, 'url': url, 't': t, 'page': 1}


def dialog_report(t): return {'e': 'observe', 't': t, 'url': 'http://x/', 'pageUrl': 'http://x/', 'dialogs': [{'tag': 'div', 'id': 'banner', 'names': ['Cookies']}], 'errors': []}


class TheNamesOfAWalk(StandInNvda):
    def setUp(self):
        super().setUp()
        self.records = []
        self.predictor = Predictor(self.records.append)

    def see(self, snapshot, *reports):
        for report in reports: self.predictor.on_page_event(report)
        self.predictor.on_snapshot(snapshot)

    def swept(self): return [(r['trigger'], r['t'], r['treeAt'], r['lists']['links']) for r in self.records if r['kind'] == 'sweep']

    def test_a_load_that_is_over_after_the_dialog_was_walked_is_recorded_from_that_walk(self):
        self.see(tree(1), dialog_report(1)); self.see(tree(2))
        self.predictor.run_sweep()      # an idle moment of the live runtime: the dialog's sweep, before the load's state is over
        self.predictor.finish()
        self.assertEqual(self.swept(), [('dialog', 1, 1, ['Law']), ('load', 1, 2, ['Law'])])
        self.assertEqual(len(self.walks), 1)

    def test_a_later_capture_of_the_same_tree_takes_the_dialogs_walk(self):
        """Each capture has its own number, duration and cause, which no walk reads."""
        self.see({**tree(1), 'seq': 1, 'ms': 40, 'why': 'mutation'}, dialog_report(1))
        self.predictor.run_sweep()
        self.see({**tree(2), 'seq': 2, 'ms': 55, 'why': 'loadComplete'}); self.predictor.finish()
        self.assertEqual([(trigger, tree_at) for trigger, _, tree_at, _ in self.swept()], [('dialog', 1), ('load', 2)])
        self.assertEqual(len(self.walks), 1)

    def test_a_load_whose_tree_changed_after_the_dialog_is_walked_again(self):
        self.see(tree(1), dialog_report(1)); self.see(tree(2)); self.see(tree(3, link='History'))
        self.predictor.finish()
        self.assertEqual(self.swept(), [('dialog', 1, 1, ['Law']), ('load', 1, 3, ['History'])])
        self.assertEqual(len(self.walks), 2)

    def test_a_load_whose_tree_differs_only_in_a_state_after_the_dialog_is_walked_again(self):
        """Speech reads a state (`visited`) that the signature does not: the dialog's lists are not what a walk of the load's tree would say."""
        self.see(tree(1), dialog_report(1))
        self.predictor.run_sweep()
        later = tree(2); later['nodes'][1]['state'] = {'visited': True}
        self.see(later); self.predictor.finish()
        self.assertEqual([(trigger, tree_at) for trigger, _, tree_at, _ in self.swept()], [('dialog', 1), ('load', 2)])
        self.assertEqual(self.walks[-1]['nodes'][1]['state'], {'visited': True})

    def test_a_route_back_to_a_tree_already_swept_as_a_state_is_not_recorded_again(self):
        self.see(tree(1, dialog=False)); self.see(tree(2, url='http://x/b', dialog=False)); self.see(tree(3, dialog=False))
        self.predictor.finish()
        self.assertEqual([trigger for trigger, *_ in self.swept()], ['load', 'route'])

    def test_a_dialog_reported_on_a_tree_already_swept_as_a_state_adds_no_sweep(self):
        self.see(tree(1)); self.see(tree(2, url='http://x/b'))      # the page has moved on: the load's state is over
        self.predictor.run_sweep()
        self.see(tree(3), dialog_report(3))      # back to the address and tree the load had, and the dialog is reported now
        self.predictor.finish()
        self.assertEqual([trigger for trigger, *_ in self.swept()], ['load', 'route'])

    def test_a_tree_the_limit_refused_is_refused_once_and_owes_no_name(self):
        with mock.patch.object(predictor_sweeps, 'PAGE_SWEEP_LIMIT', 0):
            self.see(tree(1), dialog_report(1))      # the dialog's alone: the load's state is not over, and a load is never refused
        self.assertEqual((self.swept(), self.predictor.skipped_sweeps, self.predictor.pending_sweeps), ([], 1, []))
        self.assertEqual([r['trigger'] for r in self.records if r['kind'] == 'sweep-skipped'], ['dialog'])


class TheRecordedSessionThroughNvda(unittest.TestCase):
    @unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
    def test_the_load_sweep_lists_what_the_dialog_sweep_lists(self):
        sweeps = {r['trigger']: r for r in replay_file(FIXTURE)['records'] if r['kind'] == 'sweep'}
        self.assertEqual(sorted(sweeps), ['dialog', 'load'])
        self.assertEqual(sweeps['load']['lists'], sweeps['dialog']['lists'])
        for name in LINKS: self.assertTrue(any(f'{name}, ' in said for said in sweeps['load']['lists']['links']), name)
        for name in HEADINGS: self.assertTrue(any(said.startswith(f'{name}, heading') for said in sweeps['load']['lists']['headings']), name)


if __name__ == '__main__': unittest.main()
