"""A11-968: a `load` that goes quiet after the test's first key is not swept again.

A page's `load` state goes quiet STATE_QUIET after its last tree, and the corpus walk's first Tab comes about that long after it, so which comes first is chance. With the Tab first, the browser's side stayed busy and the
state ended some 40 keys into the walk; `end_state` then set `page.quiet`, so the next Tab took itself for the test's first one, and swept the tree before it, with the menu the walk had opened, as a late `load`
(18503 and 18686 lost 27 and 17 units in such a reading).

The order is forced with made-up trees and the stand-ins of test_node_loss.py, so that no NVDA is needed."""
import os, sys, time, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import main
from predictor import page_states
from predictor.predictor import Predictor
from test_a11_935_focused_dialog import window
from test_empty_load_sweep import page
from test_node_loss import StandInNvda

KEY_AT = 2000      # ms on the page's clock: after the loaded tree


def tab(t): return {'e': 'keydown', 't': t, 'key': 'Tab', 'page': 1, 'url': 'http://x/'}


def read(t, links, why):
    """A tree of the page with `links` links, read for `why`."""
    return dict(page(t, links=links), why=[why])


class QuietAndTheFirstKey(StandInNvda):
    def setUp(self):
        super().setUp()
        self.records = []
        self.predictor = Predictor(self.records.append)

    def idle(self, seconds_on, busy=False):
        """What the runtime does when nothing has come, `seconds_on` seconds after now. Every sweep that is due is made."""
        for _ in range(3): main.idle(self.predictor, busy, {}, time.time() + seconds_on)

    def press(self, t):
        self.predictor.on_page_event(tab(t))
        self.predictor.on_snapshot(read(t + 1, 5, 'keydown'))

    def the_walk_opens_a_menu_and_goes_on(self):
        self.predictor.on_snapshot(read(KEY_AT + 500, 60, 'focusin'))
        self.press(KEY_AT + 1000)
        self.predictor.finish()

    def loads(self): return [len(r['lists']['links']) for r in self.records if r['kind'] == 'sweep' and r['trigger'] == 'load']

    def test_a_load_that_ends_after_the_first_key_is_not_swept_again_at_the_next(self):
        self.predictor.on_snapshot(page(1, links=5))
        self.press(KEY_AT)
        self.idle(page_states.STATE_QUIET + page_states.BUSY_HOLD + 1, busy=True)
        self.the_walk_opens_a_menu_and_goes_on()
        self.assertEqual(self.loads(), [5])

    def test_so_is_one_whose_tree_for_the_key_has_not_come_yet(self):
        self.predictor.on_snapshot(page(1, links=5))
        self.predictor.on_page_event(tab(KEY_AT))
        self.idle(page_states.STATE_QUIET + page_states.BUSY_HOLD + 1, busy=True)
        self.the_walk_opens_a_menu_and_goes_on()
        self.assertEqual(self.loads(), [5])

    def test_a_load_that_is_quiet_before_the_first_key_is_the_only_one(self):
        self.predictor.on_snapshot(page(1, links=5))
        self.idle(page_states.STATE_QUIET + 1)
        self.press(KEY_AT)
        self.the_walk_opens_a_menu_and_goes_on()
        self.assertEqual(self.loads(), [5])

    def test_a_page_that_changed_after_its_quiet_is_still_swept_from_the_tree_before_the_key(self):
        """A11-935."""
        self.predictor.on_snapshot(page(1, links=5))
        self.idle(page_states.STATE_QUIET + 1)
        self.predictor.on_snapshot(page(1000, links=7))
        self.press(KEY_AT)
        self.predictor.finish()
        self.assertEqual(self.loads(), [5, 7])

    def test_a_load_that_the_key_s_own_arrival_ends_is_still_swept_from_the_tree_before_the_key(self):
        """A11-959: the predictor is behind, and no idle moment ended the state. The key was pressed before the last tree was read."""
        arrived = time.time()
        self.predictor.on_snapshot(page(1, links=5), arrived=arrived)
        self.predictor.on_snapshot(page(KEY_AT, links=7), arrived=arrived + page_states.STATE_QUIET / 2)
        self.predictor.on_page_event(tab(KEY_AT - 500), arrived=arrived + 2 * page_states.STATE_QUIET + 1)
        self.predictor.finish()
        self.assertEqual(self.loads(), [7, 5])

    def test_a_key_that_arrives_late_still_counts_for_the_tree_that_its_arrival_ends(self):
        """The focus may be in the dialog because of the key: the load is read from the page, and not from the dialog alone."""
        arrived = time.time()
        self.predictor.on_snapshot(window(1, focus=0), arrived=arrived)
        self.predictor.on_snapshot(window(KEY_AT), arrived=arrived)
        self.predictor.on_page_event(tab(KEY_AT - 500), arrived=arrived + page_states.STATE_QUIET + 1)
        self.predictor.finish()
        (first, *_) = [r for r in self.records if r['kind'] == 'sweep' and r['trigger'] == 'load']
        self.assertNotIn('dialogOnly', first['tree'])

    def test_keys_of_a_browser_that_was_replaced_say_nothing_of_the_new_one_s_pages(self):
        """Its numbers for pages begin again."""
        self.predictor.on_snapshot(page(1, links=5))
        self.press(KEY_AT)
        self.predictor.restart()
        self.predictor.on_snapshot(page(5000, links=6))
        self.idle(page_states.STATE_QUIET + 1)
        self.predictor.on_snapshot(page(6000, links=8))
        self.predictor.finish()
        self.assertEqual(self.loads(), [5, 6, 8])

    def test_nor_do_they_keep_a_focused_dialog_of_the_new_one_from_being_read_alone(self):
        self.press(KEY_AT)
        self.predictor.restart()
        self.predictor.on_snapshot(window(5000))
        self.predictor.finish()
        self.assertTrue([r for r in self.records if r['kind'] == 'sweep' and r['trigger'] == 'load'][-1]['tree'].get('dialogOnly'))

    def test_a_new_document_after_keys_on_the_one_before_still_gets_its_late_sweep(self):
        self.predictor.on_snapshot(page(1, links=5))
        self.press(KEY_AT)
        def next_document(t, links):
            snap = page(t, links=links)
            snap['nodes'][0] = dict(snap['nodes'][0], uid=1000)
            return snap
        self.predictor.on_snapshot(next_document(5000, 6))
        self.idle(page_states.STATE_QUIET + 1)
        self.predictor.on_snapshot(next_document(6000, 8))
        self.predictor.finish()
        self.assertEqual(self.loads(), [5, 6, 8])


if __name__ == '__main__': unittest.main()
