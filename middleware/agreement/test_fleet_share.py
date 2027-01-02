"""A11-908. python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_fleet_share.py'   (from the repository root)"""
import json, os, sys, tempfile, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fleet_share as share
import measure
import round2_records as records

EXAM_6 = os.path.join(HERE, '..', 'results', 'production-exam-6')


def record(stops=(), headings=(), left_open=(), stop=None):
    observed = {'focusOrder': {'leftOpen': list(left_open)}, 'headings': {'stop': stop or {}}}
    return {'status': 200, 'capture': {'structure': {'headings': list(headings)}, 'interaction': {'focusOrder': list(stops)}, 'observed': observed, 'diagnostics': []}}


def setUpModule():
    """`measure.compare` labels each unit's shape from NVDA's source, which CI's runner does not have. No count here reads a shape."""
    patcher = mock.patch.object(measure, 'shape_of', return_value=())
    patcher.start()
    unittest.addModuleCleanup(patcher.stop)


def counted(first, second):
    return share.count(['a'], lambda address, k: (first, second)[k])['lines']


class Lines(unittest.TestCase):
    def units(self, lines): return {line: found['units'] for line, found in lines.items() if found['units']}

    def test_units_the_two_captures_agree_on_are_comparable_and_the_others_disagree(self):
        first, second = record(headings=['one, heading', 'two, heading']), record(headings=['one, heading'])
        self.assertEqual(self.units(counted(first, second)), {share.COMPARABLE: 1, share.DIFFER: 1})

    def test_a_disclosure_left_open_sets_aside_what_was_read_after_a_press_and_no_more(self):
        first = record(stops=['a, link'], headings=['one, heading'], left_open=['Menu, button, expanded'])
        self.assertEqual(self.units(counted(first, first)), {share.LEFT_OPEN: 1, share.COMPARABLE: 1})

    def test_links_swept_before_the_form_fields_were_not_read_after_a_press(self):
        """A11-1236: as measure.py compares them."""
        first = record(stops=['a, link'], headings=['one, heading'], left_open=['Menu, button, expanded'])
        first['capture']['structure']['links'] = ['b, link']
        first['capture']['diagnostics'] = [{'event': 'sweep', 'type': label} for label in ('heading', 'landmark', 'link', 'formField', 'list', 'frame', 'graphic')]
        self.assertEqual(self.units(counted(first, first)), {share.LEFT_OPEN: 1, share.COMPARABLE: 2})

    def test_a_list_whose_sweep_gave_up_is_not_finished(self):
        first = record(headings=['one, heading'], stop={'next': 'cap'})
        self.assertEqual(self.units(counted(first, first)), {share.UNFINISHED: 1})

    def test_a_budget_list_whose_forward_walk_is_not_modelled_is_not_finished(self):
        def budgeted(forward):
            found = record(headings=['one, heading'], stop={'prev': 'budget', 'next': 'budget'})
            found['capture']['diagnostics'] = [{'event': 'sweep', 'type': 'heading', 'prevStop': 'budget', 'forward': forward}, {'event': 'sweepStepPlan', 'fromCensus': True, 'caps': {'heading': 5}}]
            return found
        self.assertEqual(self.units(counted(budgeted('somethingNew'), budgeted('somethingNew'))), {share.UNFINISHED: 1})
        self.assertEqual(self.units(counted(budgeted('fromHere'), budgeted('fromHere'))), {share.COMPARABLE: 1})

    def test_a_walk_that_leaves_the_page_counts_those_stops_outside(self):
        first = record(stops=['a, link', 'Search tabs, button, focused, collapsed'])
        self.assertEqual(self.units(counted(first, first)), {share.OUTSIDE: 1, share.COMPARABLE: 1})

    def test_a_page_with_no_first_capture_is_refused(self):
        with self.assertRaises(ValueError): share.count(['a'], lambda address, k: None)


class FailedProbe(unittest.TestCase):
    """A11-1122: a channel a probe of ours failed on is in a line of its own, and one that failed in the second capture only is not the captures disagreeing."""

    def test_the_first_captures_failure_is_its_own_line_and_the_seconds_is_no_disagreement(self):
        first, broken = record(headings=['one, heading', 'two, heading']), record(headings=['one, heading'])
        broken['capture'].setdefault('observed', {})['headings'] = {'asked': True, 'failed': {'step': 's', 'message': 'm'}}
        failed = share.count(['a'], lambda address, k: broken if k == 0 else first)
        self.assertEqual((failed['lines'][share.PROBE_FAILED]['units'], failed['lines'][share.DIFFER]['units']), (1, 0))
        self.assertIn('| probe failed |', share.table({'one': failed}))
        second = share.count(['a'], lambda address, k: first if k == 0 else broken)
        self.assertEqual((second['lines'][share.DIFFER]['units'], second['lines'][share.COMPARABLE]['units']), (0, 2))
        self.assertNotIn('probe failed', share.table({'one': second}))


class Table(unittest.TestCase):
    def test_each_line_gives_its_units_share_and_pages_side_by_side(self):
        first = record(headings=['one, heading'])
        found = share.count(['a'], lambda address, k: first)
        said = share.table({'one': found, 'two': found}).splitlines()
        self.assertEqual(said[2], '| all units | 1, 1 pages | 1, 1 pages |')
        self.assertIn('| comparable | 1 (100.0%), 1 pages | 1 (100.0%), 1 pages |', said)


class ExamSix(unittest.TestCase):
    def test_exam_6s_committed_records_give_its_row(self):
        folder = tempfile.mkdtemp(prefix='ae-share-')
        records.unpack(EXAM_6, folder)
        with open(os.path.join(EXAM_6, records.PAGES), encoding='utf-8') as f: addresses = [p['url'] for p in json.load(f)['sample']]
        found = share.count(addresses, share.records_in_dir(folder))
        self.assertEqual(found['units'], 8009)
        # exam 6 was read by a worker that swept the links before the form fields, so from A11-1236 its links are not left open. Its committed fleet-share.json keeps the row it was made with
        self.assertEqual({line: (v['units'], v['pages']) for line, v in found['lines'].items() if v['units']},
                         {share.COMPARABLE: (4728, 40), share.LEFT_OPEN: (3143, 23), share.UNFINISHED: (56, 2), share.DIFFER: (82, 7)})


if __name__ == '__main__': unittest.main()
