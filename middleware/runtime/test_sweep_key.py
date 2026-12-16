"""A11-640: a finished state was keyed by the page's address as it was then, which on a route is the NEXT state's: two routes with the same tree were taken for one state, and the later one got no sweep and no
`sweep-skipped` record either. With stand-ins for NVDA (test_node_loss.py), so that these run wherever the others do."""
import unittest

import predict
from test_node_loss import StandInNvda, tree


def at(t, address): return tree(t, url=address, dialog=False)


class TheKeyOfASweep(StandInNvda):
    def setUp(self):
        super().setUp()
        self.records = []
        self.predictor = predict.Predictor(self.records.append)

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
        self.assertEqual(list(self.predictor.pages[1].swept), [('http://x/', predict.tree_signature(first))])


if __name__ == '__main__': unittest.main()
