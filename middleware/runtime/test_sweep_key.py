"""A11-640: a finished state was keyed by the page's address as it was then, which on a route is the NEXT state's: two routes with the same tree were taken for one state, and the later one got no sweep and no
`sweep-skipped` record either. With stand-ins for NVDA (test_node_loss.py), so that these run wherever the others do."""
import unittest

from predictor import trees
from predictor.predictor import Predictor
from test_empty_load_sweep import page, stub
from test_node_loss import StandInNvda, dialog_report, tree


def at(t, address, **kw): return tree(t, url=address, dialog=False, **kw)


def moved(snap, address):
    """The same tree, at another address."""
    return {**snap, 'url': address, 'nodes': [{**snap['nodes'][0], 'docUrl': address}, *snap['nodes'][1:]]}


class TheKeyOfASweep(StandInNvda):
    def setUp(self):
        super().setUp()
        self.records = []
        self.predictor = Predictor(self.records.append)

    def swept(self):
        self.predictor.finish()
        self.assertEqual([r for r in self.records if r['kind'] == 'sweep-skipped'], [])
        return [(r['trigger'], r['url']) for r in self.records if r['kind'] == 'sweep']

    def test_two_routes_with_the_same_tree_are_swept_once_each(self):
        for t, address in enumerate(('http://x/', 'http://x/b'), 1): self.predictor.on_snapshot(at(t, address))
        self.assertEqual(self.swept(), [('load', 'http://x/'), ('route', 'http://x/b')])

    def test_the_same_address_with_the_same_tree_is_still_swept_once(self):
        for t, address in enumerate(('http://x/', 'http://x/b', 'http://x/', 'http://x/b'), 1): self.predictor.on_snapshot(at(t, address))
        self.assertEqual(self.swept(), [('load', 'http://x/'), ('route', 'http://x/b')])

    def test_the_state_a_route_ended_is_held_under_its_own_address(self):
        first = at(1, 'http://x/')
        for snap in (first, at(2, 'http://x/b')): self.predictor.on_snapshot(snap)
        self.assertEqual(list(self.predictor.pages[1].swept), [('http://x/', trees.tree_signature(first))])

    def test_a_page_that_changed_back_keeps_its_late_sweep_when_a_route_ends_it(self):
        self.predictor.on_snapshot(at(1, 'http://x/'))
        self.predictor.settle_states(2e12)      # the load went quiet, and was swept
        for snap in (at(2, 'http://x/', link='Offers'), at(3, 'http://x/'), at(4, 'http://x/b')): self.predictor.on_snapshot(snap)
        self.assertEqual(self.predictor.pages[1].late_sweeps, 0)

    def test_an_empty_load_is_retried_though_the_page_has_moved_to_the_same_tree_elsewhere(self):
        for snap in (page(1, links=200), stub(2), moved(page(3, links=200), 'http://x/b')): self.predictor.on_snapshot(snap)
        self.predictor.finish()
        load = next(r for r in self.records if r['kind'] == 'sweep' and r['trigger'] == 'load')
        self.assertEqual(len(load['lists']['links']), 200)

    def test_a_run_that_fails_does_not_tell_a_state_twice_that_has_a_walk(self):
        self.predictor.on_page_event(dialog_report(1))
        self.predictor.on_snapshot(tree(1))      # the dialog's walk, of the tree the load's state has
        self.predictor.on_snapshot({**moved(tree(2), 'http://x/b'), 'nodes': [{**moved(tree(2), 'http://x/b')['nodes'][0], 'docLoaded': False}]})      # the page is going elsewhere
        self.predictor.abandon(RuntimeError('boom'))
        self.assertEqual([r['trigger'] for r in self.records if r['kind'] == 'sweep-skipped'], ['dialog'])


if __name__ == '__main__': unittest.main()
