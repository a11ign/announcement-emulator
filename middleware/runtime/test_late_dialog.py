"""A11-742: the predictor tells a dialog that opens mid-walk as a `dialogs` record in the fleet's shape, and a dialog in a frame and a native box as marks of their own."""
import os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from predictor import matching
from predictor.predictor import Predictor
from dialog_events import is_dialog_event
from test_empty_load_sweep import page
from test_node_loss import StandInNvda


def shown(**over): return {'id': 0, 'role': 'dialog', 'name': 'Join', 'modal': True, 'focusInside': False, 'trigger': 'timer', **over}
def observe(t, open=(), closed=(), frames=()): return {'e': 'observe', 't': t, 'page': 1, 'url': 'http://x/', 'pageUrl': 'http://x/', 'dialogs': [], 'errors': [], 'shared': {'open': list(open), 'closed': list(closed)}, 'frameDialogs': list(frames)}
def tab(t, shift=False): return {'e': 'keydown', 't': t, 'page': 1, 'url': 'http://x/', 'pageUrl': 'http://x/', 'key': 'Tab', 'code': 'Tab', 'ctrl': False, 'alt': False, 'meta': False, 'shift': shift}


class TheLateDialog(StandInNvda):
    def setUp(self):
        super().setUp()
        self.records = []
        self.predictor = Predictor(self.records.append)
        self.predictor.on_snapshot(page(1, links=3))
        self.t0 = self.predictor.pages[1].last['t']

    def run_events(self, *events):
        for e in events: self.predictor.on_page_event(e)
        self.predictor.finish()
        return [r for r in self.records if r['kind'] == 'dialogs']

    def test_a_timed_modal_dialog_after_the_third_tab_is_one_event_at_step_3(self):
        t = self.t0
        (record,) = self.run_events(observe(t + 1), tab(t + 100), tab(t + 200), tab(t + 300, shift=True), observe(t + 350, [shown(focusInside=True)]), tab(t + 400))
        (opened,) = record['events']
        self.assertTrue(is_dialog_event(opened))
        self.assertEqual((opened['event'], opened['step'], opened['modal'], opened['focusMovedIn'], opened['trigger'], opened['role'], opened['name']), ('dialogOpened', 3, True, True, 'timer', 'dialog', 'Join'))
        self.assertEqual((record['page'], record['url']), (1, 'http://x/'))

    def test_a_dialog_before_any_tab_has_a_null_step(self):
        (record,) = self.run_events(observe(self.t0 + 1, [shown(trigger='load')]))
        self.assertIsNone(record['events'][0]['step'])

    def test_a_dialog_that_closes_is_told_with_its_step(self):
        t = self.t0
        (record,) = self.run_events(tab(t + 10), observe(t + 20, [shown()]), tab(t + 30), observe(t + 40, [], [{'id': 0, 'trigger': 'key'}]))
        self.assertEqual([(e['event'], e['step']) for e in record['events']], [('dialogOpened', 1), ('dialogClosed', 2)])

    def test_a_dialog_that_is_not_modal_is_told_by_no_record(self):
        self.assertEqual(self.run_events(observe(self.t0 + 5, [shown(modal=False)])), [])

    def test_a_page_without_a_dialog_has_no_dialogs_record(self):
        self.assertEqual(self.run_events(observe(self.t0 + 1), tab(self.t0 + 5)), [])

    def test_a_dialog_in_a_frame_is_an_observe_mark_and_no_event(self):
        self.run_events(tab(self.t0 + 5), observe(self.t0 + 9, frames=[{'role': 'dialog', 'name': 'Sign up', 'modal': True}]))
        self.assertEqual([r for r in self.records if r['kind'] == 'dialogs'], [])
        (mark,) = [r for r in self.records if r['kind'] == 'observe' and r.get('what') == 'frame-dialog']
        self.assertEqual((mark['step'], mark['role'], mark['modal']), (1, 'dialog', True))

    def test_a_native_box_is_a_mark_with_its_type_and_step(self):
        self.run_events(tab(self.t0 + 5), {'e': 'native-dialog', 'type': 'confirm', 't': self.t0 + 9, 'page': 1, 'url': 'http://x/', 'pageUrl': 'http://x/'})
        (mark,) = [r for r in self.records if r['kind'] == 'observe' and r.get('what') == 'native-dialog']
        self.assertEqual((mark['type'], mark['step']), ('confirm', 1))
        self.assertEqual([r for r in self.records if r['kind'] == 'dialogs'], [])

    def test_a_report_of_only_the_shared_dialogs_is_no_event_a_test_can_lose(self):
        """As before: `tells_something` is about the old `dialogs` and `errors`, so a page with no tree for such a report is not given a `lost` record."""
        self.assertFalse(matching.tells_something(observe(1, [shown()], frames=[{'role': 'dialog', 'name': None, 'modal': False}])))


if __name__ == '__main__': unittest.main()
