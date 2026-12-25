"""A11-656: an error record carries the time (and the page, where the body has one) of what the predictor raised on, so that the middleware gives it to the test that was running."""
import os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import main
from test_node_loss import StandInNvda


class Raising:
    """A predictor whose every call raises, but for the ones a test lets work."""
    sweeping = []
    def __init__(self, **works): self.works = works
    def fail(self, name): raise TypeError(f'{name} broke')
    def on_page_event(self, event, arrived=None): self.fail('on_page_event')
    def on_snapshot(self, snap, arrived=None): self.fail('on_snapshot')
    def collect_sweeps(self): self.fail('collect_sweeps')
    def restart(self): self.fail('restart')
    def settle_events(self, now): self.fail('idle')
    def settle_states(self, now, reading=False): pass
    def awaiting_tree(self, now): return False
    def run_sweep(self): pass


class ErrorRecords(StandInNvda):
    def setUp(self):
        super().setUp()
        self.sent = []; self.now = 1700000000.5
        self.feed = main.Feed(Raising(), self.sent.append, lambda: self.now)

    def errors(self): return [m['rec'] for m in self.sent if m['rec']['kind'] == 'error']

    def test_a_page_event_that_raises_is_dated_by_its_own_time_and_has_its_page(self):
        self.feed.handle('page', {'e': 'keydown', 't': 1700000000123, 'page': 4, 'url': 'http://x/'})
        self.assertEqual(self.errors(), [{'kind': 'error', 't': 1700000000123, 'page': 4, 'url': 'http://x/', 'where': 'page', 'message': 'TypeError: on_page_event broke'}])

    def test_a_page_event_whose_time_is_not_a_number_is_dated_by_the_feeds_clock(self):
        self.feed.handle('page', {'e': 'keydown', 't': '1700000000123', 'page': 4})
        self.assertEqual(self.errors()[0]['t'], 1700000000500)

    def test_a_page_event_with_no_page_has_none(self):
        self.feed.handle('page', {'e': 'keydown', 't': 5})
        self.assertNotIn('page', self.errors()[0])

    def test_a_snapshot_that_raises_carries_its_time_page_and_url(self):
        self.feed.arrive('snap', {'seq': 0, 't': 1700000000200, 'page': 2, 'url': 'http://x/y', 'nodes': []}, self.now)
        self.assertEqual(self.errors(), [{'kind': 'error', 't': 1700000000200, 'page': 2, 'url': 'http://x/y', 'where': 'snapshot', 'message': 'TypeError: on_snapshot broke'}])

    def test_a_sweeps_results_that_raise_are_dated_by_the_clock(self):
        self.feed.handle('swept', {})
        self.assertEqual(self.errors(), [{'kind': 'error', 't': 1700000000500, 'where': 'swept', 'message': 'TypeError: collect_sweeps broke'}])

    def test_an_idle_moment_that_raises_is_dated_by_the_clock(self):
        self.feed.tick(lambda: False)
        self.assertEqual(self.errors(), [{'kind': 'error', 't': 1700000000500, 'where': 'idle', 'message': 'TypeError: idle broke'}])

    def test_a_restart_that_raises_is_dated_by_the_clock(self):
        self.feed.arrive('ready', {'t': 1700000000300}, self.now)
        self.assertEqual([(r['where'], r['t']) for r in self.errors()], [('restart', 1700000000500)])

    def test_a_finish_that_raises_is_dated_by_the_clock(self):
        class Finishing(Raising):
            def finish(self): self.fail('finish')
            def abandon(self, why): return {}
        feed = main.Feed(Finishing(), self.sent.append, lambda: self.now); feed.drained()
        self.assertEqual([(r['where'], r['t']) for r in self.errors()], [('finish', 1700000000500)])

    def test_the_same_failure_in_a_row_is_still_told_once(self):
        for _ in range(3): self.feed.tick(lambda: False)
        self.assertEqual(len(self.errors()), 1)


if __name__ == '__main__': unittest.main()
