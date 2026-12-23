"""A11-908. python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_fleet_share.py'   (from the repository root)"""
import json, os, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fleet_share as share
import round2_records as records

EXAM_6 = os.path.join(HERE, '..', 'results', 'production-exam-6')


def record(stops=(), headings=(), left_open=(), stop=None):
    observed = {'focusOrder': {'leftOpen': list(left_open)}, 'headings': {'stop': stop or {}}}
    return {'status': 200, 'capture': {'structure': {'headings': list(headings)}, 'interaction': {'focusOrder': list(stops)}, 'observed': observed, 'diagnostics': []}}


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

    def test_a_list_whose_sweep_gave_up_is_not_finished(self):
        first = record(headings=['one, heading'], stop={'next': 'cap'})
        self.assertEqual(self.units(counted(first, first)), {share.UNFINISHED: 1})

    def test_a_walk_that_leaves_the_page_counts_those_stops_outside(self):
        first = record(stops=['a, link', 'Search tabs, button, focused, collapsed'])
        self.assertEqual(self.units(counted(first, first)), {share.OUTSIDE: 1, share.COMPARABLE: 1})

    def test_a_page_with_no_first_capture_is_refused(self):
        with self.assertRaises(ValueError): share.count(['a'], lambda address, k: None)


class ExamSix(unittest.TestCase):
    def test_exam_6s_committed_records_give_its_row(self):
        folder = tempfile.mkdtemp(prefix='ae-share-')
        records.unpack(EXAM_6, folder)
        with open(os.path.join(EXAM_6, records.PAGES), encoding='utf-8') as f: addresses = [p['url'] for p in json.load(f)['sample']]
        found = share.count(addresses, share.records_in_dir(folder))
        self.assertEqual(found['units'], 8009)
        self.assertEqual({line: (v['units'], v['pages']) for line, v in found['lines'].items() if v['units']},
                         {share.COMPARABLE: (3512, found['lines'][share.COMPARABLE]['pages']), share.LEFT_OPEN: (4409, 23), share.UNFINISHED: (56, 2), share.DIFFER: (32, 6)})


if __name__ == '__main__': unittest.main()
