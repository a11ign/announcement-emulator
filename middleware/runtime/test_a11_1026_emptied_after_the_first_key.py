"""A11-1026: a page that empties itself after the test's first key is not swept again half drawn.

18112 empties itself as the corpus walk reaches its search field, and draws again (A11-875). With the walk's first Tab within STATE_QUIET of the page's last tree, the `load` state was still open, and it ended some
13 s into the walk; `end_state` then set `page.quiet`, so the next Tab swept the half-drawn page as a late `load`, whose lists replaced the whole page's (246 of 347 units instead of 346). A11-968 closed that path;
its tests hold a page whose menu opens, not one that takes things away, which `on_snapshot` handles on another branch.

The order is forced with made-up trees and the stand-ins of test_node_loss.py, so that no NVDA is needed."""
import os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import test_a11_968_quiet_after_a_key as a968      # the module, so that its test class is not run again from here
from predictor import page_states
from predictor.predictor import Predictor
from test_empty_load_sweep import page
from test_node_loss import StandInNvda

KEY_AT = a968.KEY_AT
WHOLE, EMPTIED, HALF_DRAWN, MOSTLY_DRAWN = 60, 4, 14, 30      # links
WALKED_ON = 13_000      # ms of walking after the first key, as on the real page: long enough that the whole page's tree is no longer kept


class EmptiedAfterTheFirstKey(StandInNvda):
    def setUp(self):
        super().setUp()
        self.records = []
        self.predictor = Predictor(self.records.append)

    idle = a968.QuietAndTheFirstKey.idle

    def press(self, t, links):
        """A Tab, and the tree read for it."""
        self.predictor.on_page_event(a968.tab(t))
        self.predictor.on_snapshot(a968.read(t + 1, links, 'keydown'))

    def the_walk_empties_the_page(self):
        self.press(KEY_AT, links=EMPTIED)
        self.press(KEY_AT + WALKED_ON, links=HALF_DRAWN)
        self.idle(page_states.STATE_QUIET + page_states.BUSY_HOLD + 1, busy=True)
        self.press(KEY_AT + WALKED_ON + 500, links=MOSTLY_DRAWN)
        self.predictor.finish()

    def loads(self): return [(len(r['lists']['links']), 'late' in r) for r in self.records if r['kind'] == 'sweep' and r['trigger'] == 'load']

    def test_a_load_that_ends_after_the_key_that_emptied_the_page_is_not_swept_again_half_drawn(self):
        self.predictor.on_snapshot(page(1, links=WHOLE))
        self.the_walk_empties_the_page()
        self.assertEqual(self.loads(), [(WHOLE, False)])

    def test_control_a_load_that_is_quiet_before_that_key_is_the_only_one_too(self):
        self.predictor.on_snapshot(page(1, links=WHOLE))
        self.idle(page_states.STATE_QUIET + 1)
        self.the_walk_empties_the_page()
        self.assertEqual(self.loads(), [(WHOLE, False)])


if __name__ == '__main__': unittest.main()
