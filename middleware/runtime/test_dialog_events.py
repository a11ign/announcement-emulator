"""A11-742: the `DialogEvent` Foresay records for a page dialog that opens or closes mid-walk, in the fleet's shape (`@a11ign/screenreader-worker/capture-events`, A11-743)."""
import json, os, subprocess, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import dialog_events
from dialog_events import DialogLog, is_dialog_event

WORKED_OPEN = {'event': 'dialogOpened', 'step': 9, 'atMs': 31200, 'role': 'dialog', 'name': 'Join our list', 'modal': True, 'focusMovedIn': True, 'trigger': 'timer'}      # the worker's own worked example (capture-events.ts)
WORKED_CLOSE = {'event': 'dialogClosed', 'step': None, 'atMs': 48000, 'role': 'alertdialog', 'name': None, 'modal': False, 'focusMovedIn': None, 'trigger': 'key'}


def shown(id_=0, role='dialog', name='Join', modal=True, inside=False, trigger='timer'): return {'id': id_, 'role': role, 'name': name, 'modal': modal, 'focusInside': inside, 'trigger': trigger}


class TheShape(unittest.TestCase):
    def test_the_workers_worked_examples_are_dialog_events(self):
        self.assertTrue(is_dialog_event(WORKED_OPEN)); self.assertTrue(is_dialog_event(WORKED_CLOSE))

    def test_a_field_more_or_less_is_not_one(self):
        self.assertFalse(is_dialog_event({**WORKED_OPEN, 'how': 'native'}))
        self.assertFalse(is_dialog_event({k: v for k, v in WORKED_OPEN.items() if k != 'trigger'}))

    def test_a_value_out_of_its_enum_or_type_is_not_one(self):
        for field, value in (('event', 'dialogMoved'), ('role', 'confirm'), ('trigger', 'click'), ('step', -1), ('step', 1.5), ('step', True), ('atMs', -1), ('modal', 1), ('name', 4), ('focusMovedIn', 'yes')):
            self.assertFalse(is_dialog_event({**WORKED_OPEN, field: value}), field)

    def test_schema_printed_by_the_module_is_json(self):
        out = subprocess.run([sys.executable, '-I', os.path.join(HERE, 'dialog_events.py'), '--schema'], capture_output=True, text=True, check=True).stdout
        self.assertEqual(json.loads(out), json.loads(json.dumps(dialog_events.DIALOG_EVENT_SCHEMA)))
        self.assertEqual(json.loads(out)['required'], ['event', 'step', 'atMs', 'role', 'name', 'modal', 'focusMovedIn', 'trigger'])


class TheLog(unittest.TestCase):
    def setUp(self): self.log = DialogLog()

    def tabs(self, *times):
        for t in times: self.log.tab(t)

    def test_a_dialog_that_opens_after_the_third_tab_is_at_step_3(self):
        self.log.report(1000, {'open': [], 'closed': []}); self.tabs(1100, 1200, 1300)
        self.log.report(1350, {'open': [shown(inside=True)], 'closed': []}); self.tabs(1400)
        (opened,), dropped = self.log.events()
        self.assertEqual((opened['event'], opened['step'], opened['atMs'], opened['focusMovedIn'], opened['trigger'], dropped), ('dialogOpened', 3, 350, True, 'timer', 0))

    def test_a_dialog_before_the_first_tab_has_no_step(self):
        self.log.report(1000, {'open': [shown(trigger='load')], 'closed': []})
        self.assertEqual([(e['step'], e['trigger']) for e in self.log.events()[0]], [(None, 'load')])

    def test_shift_tab_is_counted_by_the_caller_as_a_tab_too(self):
        self.log.report(0, {'open': [], 'closed': []}); self.tabs(10, 20)
        self.log.report(25, {'open': [shown()], 'closed': []})
        self.assertEqual(self.log.events()[0][0]['step'], 2)

    def test_a_dialog_that_closes_is_a_second_event_with_the_same_final_focus(self):
        self.log.report(0, {'open': [shown()], 'closed': []}); self.tabs(10)
        self.log.report(20, {'open': [shown(inside=True)], 'closed': []})
        self.log.report(30, {'open': [], 'closed': [{'id': 0, 'trigger': 'key'}]})
        opened, closed = self.log.events()[0]
        self.assertEqual((opened['event'], opened['focusMovedIn'], closed['event'], closed['focusMovedIn'], closed['trigger'], closed['step']), ('dialogOpened', True, 'dialogClosed', True, 'key', 1))

    def test_focus_that_never_went_in_is_false(self):
        self.log.report(0, {'open': [shown()], 'closed': []})
        self.assertIs(self.log.events()[0][0]['focusMovedIn'], False)

    def test_a_dialog_gone_without_the_page_saying_how_is_closed_by_an_unknown_trigger(self):
        self.log.report(0, {'open': [shown()], 'closed': []}); self.log.report(5, {'open': [], 'closed': []})
        self.assertEqual(self.log.events()[0][1]['trigger'], 'unknown')

    def test_a_dialog_reported_again_is_not_opened_again(self):
        for t in (0, 5, 9): self.log.report(t, {'open': [shown()], 'closed': []})
        self.assertEqual(len(self.log.events()[0]), 1)

    def test_a_dialog_that_is_not_modal_is_no_event(self):
        self.log.report(0, {'open': [shown(modal=False)], 'closed': []}); self.log.report(5, {'open': [], 'closed': []})
        self.assertEqual(self.log.events(), ([], 0))
        self.assertEqual(self.log.flush(1, 'http://x/'), [])

    def test_a_frames_dialog_that_is_not_modal_is_no_mark(self):
        self.log.frame(5, [{'role': 'dialog', 'name': 'News', 'modal': False}])
        self.assertEqual(self.log.flush(1, 'http://x/'), [])

    def test_an_unknown_trigger_becomes_unknown(self):
        self.log.report(0, {'open': [shown(trigger='hover')], 'closed': []})
        self.assertEqual(self.log.events()[0][0]['trigger'], 'unknown')

    def test_every_event_is_a_dialog_event(self):
        self.log.report(0, {'open': [shown(0), shown(1, 'alertdialog', None, True)], 'closed': []}); self.tabs(3)
        self.log.report(9, {'open': [], 'closed': [{'id': 0, 'trigger': 'scroll'}]})
        events = self.log.events()[0]
        self.assertEqual(len(events), 4)
        self.assertTrue(all(is_dialog_event(e) for e in events))

    def test_at_most_fifty_events_are_kept_and_the_rest_counted(self):
        for i in range(40):
            self.log.report(i * 10, {'open': [shown(i)], 'closed': []}); self.log.report(i * 10 + 5, {'open': [], 'closed': []})
        events, dropped = self.log.events()
        self.assertEqual((len(events), dropped), (50, 30))

    def test_a_dialog_in_a_frame_is_no_dialog_event_and_is_told_once(self):
        self.log.frame(5, [{'role': 'dialog', 'name': 'Sign up', 'modal': True}]); self.log.frame(9, [{'role': 'dialog', 'name': 'Sign up', 'modal': True}])
        records = self.log.flush(2, 'http://x/')
        self.assertEqual([(r['kind'], r['what'], r['modal']) for r in records], [('observe', 'frame-dialog', True)])

    def test_a_native_box_is_a_mark_with_its_step_and_no_dialog_event(self):
        self.tabs(1, 2); self.log.native(5, 'confirm')
        (record,) = self.log.flush(1, 'http://x/')
        self.assertEqual((record['kind'], record['what'], record['type'], record['step']), ('observe', 'native-dialog', 'confirm', 2))

    def test_flush_forgets_the_dialogs_and_keeps_the_walk(self):
        self.tabs(1); self.log.report(2, {'open': [shown()], 'closed': []})
        (record,) = self.log.flush(1, 'http://x/')
        self.assertEqual((record['kind'], record['originT'], len(record['events'])), ('dialogs', 1, 1))
        self.assertEqual(self.log.flush(1, 'http://x/'), [])
        self.log.report(9, {'open': [shown(7)], 'closed': []})
        self.assertEqual(self.log.events()[0][0]['step'], 1)

    def test_a_page_that_had_no_dialog_has_no_record(self):
        self.tabs(1); self.log.report(2, {'open': [], 'closed': []})
        self.assertEqual(self.log.flush(1, 'http://x/'), [])


if __name__ == '__main__': unittest.main()
