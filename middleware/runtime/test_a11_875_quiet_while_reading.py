"""A11-875: a `load` is not quiet while a tree of it is being read.

On the saved page 18112 the last small tree (896 nodes) arrived at 6.81 s, the read of the full tree (5,931 nodes) began at 7.34 s and arrived at 8.96 s, and `idle` ended the state "quiet" 1.5 s after the small one, with that
read under way (`busy` true at every tick of it). The first Tab's keydown then cleared `page.quiet`, so the full tree could not open the load again, and the lower half of the page was in no sweep.

The sequence is told with made-up trees and the stand-ins of test_node_loss.py, so that no NVDA is needed."""
import os, sys, time, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import main
from predictor import page_states
from predictor.predictor import Predictor
from test_empty_load_sweep import page
from test_node_loss import StandInNvda

KEY_AT = 2000      # ms on the page's clock: after the small tree, and after the full tree's read began


def tab(t): return {'e': 'keydown', 't': t, 'key': 'Tab', 'page': 1, 'url': 'http://x/'}


class QuietWhileATreeIsRead(StandInNvda):
    def setUp(self):
        super().setUp()
        self.records = []
        self.predictor = Predictor(self.records.append)

    def idle(self, seconds_on, busy):
        """What the runtime does when nothing has come, `seconds_on` seconds after now. Every sweep that is due is made."""
        for _ in range(3): main.idle(self.predictor, busy, {}, time.time() + seconds_on)

    def loads(self): return [r for r in self.records if r['kind'] == 'sweep' and r['trigger'] == 'load']

    def test_the_full_tree_read_while_the_page_looked_quiet_is_the_load_that_is_swept(self):
        self.predictor.on_snapshot(page(1, links=5))
        self.idle(page_states.STATE_QUIET + 1, busy=True)
        self.predictor.on_page_event(tab(KEY_AT))
        self.predictor.on_snapshot(page(KEY_AT - 500, links=60))      # its read began before the key
        self.idle(page_states.STATE_QUIET + 1, busy=False)
        self.assertEqual([len(r['lists']['links']) for r in self.loads()], [60])

    def test_a_read_that_never_ends_holds_the_state_no_longer_than_the_bound(self):
        """No sweep is made while the browser is busy, so what is asked is whether the state is over."""
        self.predictor.on_snapshot(page(1, links=5))
        (state_page,) = self.predictor.pages.values()
        self.idle(page_states.STATE_QUIET + page_states.BUSY_HOLD - 0.5, busy=True)
        self.assertIsNotNone(state_page.state)
        self.idle(page_states.STATE_QUIET + page_states.BUSY_HOLD + 1, busy=True)
        self.assertIsNone(state_page.state)

    def test_with_nothing_being_read_the_state_ends_after_the_quiet(self):
        self.predictor.on_snapshot(page(1, links=5))
        self.idle(page_states.STATE_QUIET - 0.5, busy=False)
        self.assertEqual(self.loads(), [])
        self.idle(page_states.STATE_QUIET + 1, busy=False)
        self.assertEqual([len(r['lists']['links']) for r in self.loads()], [5])


if __name__ == '__main__': unittest.main()
