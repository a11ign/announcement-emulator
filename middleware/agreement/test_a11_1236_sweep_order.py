"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_a11_1236_sweep_order.py'   (from the repository root)

A11-1236: which lists the fleet read before which comes from the record's `sweep` marks: a later worker reads the links before the form fields and the graphics last."""
import os, sys, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import quiet_monitoring  # noqa: E402,F401
import without_host_records      # noqa: E402
import measure      # noqa: E402

def setUpModule():
    """`measure.compare` labels each unit's shape from NVDA's source, which CI's runner does not have. Nothing here reads a shape."""
    without_host_records.setUpModule()
    patcher = mock.patch.object(measure, 'shape_of', return_value=())
    patcher.start()
    unittest.addModuleCleanup(patcher.stop)


tearDownModule = without_host_records.tearDownModule


OLD = ('heading', 'landmark', 'formField', 'graphic', 'link', 'list', 'frame')      # capture protocol 24
NEW = ('heading', 'landmark', 'link', 'formField', 'list', 'frame', 'graphic')


def record(labels, *more): return {'capture': {'diagnostics': [{'event': 'sweep', 'type': label} for label in labels] + list(more)}}


def planned(**lists): return {'sweeps': [{'trigger': 'load', 'lists': {}, 'census': {'heading': 1}, 'planned': {'plan': PLAN, 'lists': lists}}]}


PLAN = {'caps': {'graphic': 3, 'link': 3}, 'forward': {'graphic': 'fromHere', 'link': 'fromHere'}}
NO_BANNER = {'fleet': [{'state': 'none'}], 'passive': [{'state': 'none'}]}


class MovedWalks(unittest.TestCase):
    def moved(self, labels, stopped):
        of = record(labels)
        of['capture']['observed'] = {stopped: {'stop': {'prev': 'budget', 'next': 'exhausted'}}}
        return list(measure.moved_walks(of, PLAN, [planned(landmarks=[], lists=[], frames=[])], lambda ch: True))

    def test_graphics_walked_last_are_no_walk_before_the_lists_and_frames(self):
        self.assertEqual(self.moved(NEW, 'graphics'), [])
        self.assertEqual(self.moved(OLD, 'graphics'), ['lists', 'frames'])

    def test_links_walked_third_are_a_walk_before_the_lists_and_frames(self):
        for order in (NEW, OLD): self.assertEqual(self.moved(order, 'links'), ['lists', 'frames'], order)

    def test_a_record_with_no_marks_is_read_in_the_old_order(self):
        self.assertEqual(self.moved((), 'graphics'), ['lists', 'frames'])


class AfterAPress(unittest.TestCase):
    def aside(self, labels, left_open=(None, None), pressed=(None, None)):
        return measure.compared_status(NO_BANNER, list(left_open), list(pressed), order=measure.sweep_order(record(labels)))['setAside']

    def test_under_left_open_the_links_swept_before_the_form_fields_are_compared(self):
        self.assertEqual(self.aside(NEW, left_open=(['Menu, button, expanded'], None)), ['stops', 'field', 'typed', 'formFields', 'graphics', 'lists', 'frames'])
        self.assertEqual(self.aside(OLD, left_open=(['Menu, button, expanded'], None)), list(measure.READ_AFTER_A_PRESS))
        self.assertEqual(self.aside((), left_open=(['Menu, button, expanded'], None)), list(measure.READ_AFTER_A_PRESS))

    def test_under_the_protocol_24_rule_too(self):
        self.assertEqual(self.aside(NEW, pressed=(['Menu, button, expanded'], None)), ['formFields', 'graphics', 'lists', 'frames'])
        self.assertEqual(self.aside(OLD, pressed=(['Menu, button, expanded'], None)), list(measure.READ_WHILE_OPEN))

    def test_a_record_that_stopped_before_the_rest_keeps_what_it_has_no_mark_of_set_aside(self):
        self.assertEqual(self.aside(NEW[:4], left_open=(['Menu, button, expanded'], None)), ['stops', 'field', 'typed', 'formFields', 'graphics', 'lists', 'frames'])

    def test_the_order_is_the_marks_with_a_second_attempts_marks_counted_once(self):
        self.assertEqual(measure.sweep_order(record((*NEW[:3], *NEW), {'event': 'sweep', 'type': 'tableCells'})), ['headings', 'landmarks', 'links', 'formFields', 'lists', 'frames', 'graphics'])


class TheMeasureItself(unittest.TestCase):
    def test_the_first_captures_marks_decide_what_a_left_open_page_compares(self):
        page = 'https://example.test/'
        def fleet(labels):
            capture = {'structure': {ch: [f'{ch} unit'] for ch in measure.LISTS}, 'interaction': {}, 'observed': {'focusOrder': {'leftOpen': ['Menu, button, expanded']}},
                       'diagnostics': [{'event': 'documentReady', 'title': 'T'}, {'event': 'structureCensus', 'heading': 1, 'link': 1}, *record(labels)['capture']['diagnostics']]}
            return {'status': 200, 'capture': capture}
        run = {'predictedSpeech': [{'cause': 'load', 'text': 'T, document', 'utterances': ['T, document']}], 'sweeps': [{'trigger': 'load', 'lists': {ch: [f'{ch} unit'] for ch in measure.LISTS}, 'census': {'heading': 1, 'link': 1}}]}
        rows, _ = measure.measure([page], {measure.slug(page): [fleet(NEW), fleet(NEW)]}, [{page: run}, {page: run}], include_unstable=True)
        compared = {r['channel'] for r in rows if r['kind'] == 'fleet-vs-passive'}
        self.assertIn('links', compared)
        self.assertNotIn('lists', compared)


if __name__ == '__main__': unittest.main()
