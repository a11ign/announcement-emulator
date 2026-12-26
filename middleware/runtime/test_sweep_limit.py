"""A11-611: the sweeps of a run were bounded at 12 for each runtime, so a worker's later pages got no `load` sweep and nothing in their report said so. Every page's `load` is swept now, its later states are bounded,
and a sweep that is not made is a `sweep-skipped` record of its page. With stand-ins for NVDA (test_node_loss.py) and for the sweeper process (test_sweeper.py), so that these run wherever the others do."""
import time, unittest
from unittest import mock

from predictor import sweeps
from predictor.predictor import Predictor
import sweeper
from test_node_loss import StandInNvda, dialog_report, tree
from test_sweeper import WithASweeper, stand_in

LIMIT = 'this page already had 6 sweeps of later states (the limit protects the run\'s time)'


def route(n):
    """The nth state a single-page app's route makes of page 1: an address and a link of its own."""
    return tree(n, url=f'http://x/{n}', link=f'Law {n}', dialog=False)


class TheBoundOfAPage(StandInNvda):
    def setUp(self):
        super().setUp()
        self.records = []
        self.predictor = Predictor(self.records.append)

    def of_kind(self, kind): return [r for r in self.records if r['kind'] == kind]

    def see(self, snapshot, *reports):
        for report in reports: self.predictor.on_page_event(report)
        self.predictor.on_snapshot(snapshot)

    def test_every_page_of_a_worker_gets_its_load_sweep(self):
        pages = list(range(1, 16))
        for page in pages: self.see({**tree(page, dialog=False), 'page': page})
        stats = self.predictor.finish()
        self.assertEqual([(r['page'], r['trigger']) for r in self.of_kind('sweep')], [(page, 'load') for page in pages])
        self.assertEqual((self.of_kind('sweep-skipped'), stats['skippedSweeps']), ([], 0))

    def test_a_pages_later_states_are_bounded_and_each_one_left_out_is_told(self):
        self.see(tree(1, dialog=False))
        for n in range(2, 10): self.see(route(n))
        stats = self.predictor.finish()
        self.assertEqual([r['trigger'] for r in self.of_kind('sweep')], ['load'] + ['route'] * 6)
        self.assertEqual([(r['trigger'], r['page'], r['url'], r['t'], r['treeAt'], r['reason']) for r in self.of_kind('sweep-skipped')],
                         [('route', 1, 'http://x/8', 8, 8, LIMIT), ('route', 1, 'http://x/9', 9, 9, LIMIT)])
        self.assertEqual(stats['skippedSweeps'], 2)

    def test_each_page_has_a_bound_of_its_own(self):
        with mock.patch.object(sweeps, 'PAGE_SWEEP_LIMIT', 1):
            for page in (1, 2): self.see({**tree(1, dialog=False), 'page': page}); self.see({**route(2), 'page': page})
            self.predictor.finish()
        self.assertEqual(sorted((r['page'], r['trigger']) for r in self.of_kind('sweep')), [(1, 'load'), (1, 'route'), (2, 'load'), (2, 'route')])

    def test_a_refused_tree_is_told_once(self):
        with mock.patch.object(sweeps, 'PAGE_SWEEP_LIMIT', 0):
            self.see(tree(1), dialog_report(1))
            self.see(tree(2), {**dialog_report(2), 'dialogs': [{'tag': 'div', 'id': 'other', 'names': ['Offers']}]})
        self.assertEqual([(r['trigger'], r['t']) for r in self.of_kind('sweep-skipped')], [('dialog', 1)])

    def test_a_load_is_swept_though_the_dialog_over_the_same_tree_was_refused(self):
        with mock.patch.object(sweeps, 'PAGE_SWEEP_LIMIT', 0):
            self.see(tree(1), dialog_report(1))
            self.predictor.finish()
        self.assertEqual([r['trigger'] for r in self.of_kind('sweep')], ['load'])


class ASweepThatIsNotMade(WithASweeper):
    def not_made(self): return [(r['trigger'], r['page'], r['url'], r['reason']) for r in self.of_kind('sweep-skipped')]

    def test_one_that_failed_is_told_for_its_page(self):
        self.predictor_with(stand_in(seconds=60)); self.two_states(); self.predictor.run_sweep()
        self.predictor.on_swept({'id': 1, 'error': "KeyError: 'uid'"})
        self.assertEqual(self.not_made(), [('load', 1, 'http://x/', "the sweep failed: KeyError: 'uid'")])

    def test_a_request_that_comes_to_a_walk_that_failed_is_told_too(self):
        self.predictor_with(stand_in(seconds=60)); self.see(tree(1), dialog_report(1)); self.see(tree(2))
        self.predictor.run_sweep()      # the dialog's
        self.predictor.on_swept({'id': 1, 'error': 'boom'})
        self.predictor.settle_states(time.time() + 10)      # the load's state is over, and the walk it would have shared has nothing
        self.assertEqual(self.not_made(), [('dialog', 1, 'http://x/', 'the sweep failed: boom'), ('load', 1, 'http://x/', 'the sweep failed: boom')])

    def test_every_state_a_lost_sweeper_did_not_sweep_is_told(self):
        self.predictor_with(stand_in(seconds=60)); self.two_states(); self.see(tree(3, url='http://x/c', link='Courses', dialog=False))
        self.predictor.run_sweep()      # the load's is with the sweeper, the first route's waits
        self.predictor.on_swept(sweeper.GONE)
        self.finish()      # the last route's state ends only now
        lost = 'the sweeper process ended before this state was swept'
        self.assertEqual(self.not_made(), [('load', 1, 'http://x/', lost), ('route', 1, 'http://x/b', lost), ('route', 1, 'http://x/c', lost)])


if __name__ == '__main__': unittest.main()
