"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement   (from the repository root)

rescore_pages.py on a made-up round: the class of the pages read again is put in place of the committed one, the units stay as committed, and a page the round did not compare is told apart."""
import json, os, tempfile, unittest

import rescore_pages as r

BUILD, READING = '160.0.8195.19', 'devtools-linux'
A, B, C, D = 'https://a.example/', 'https://b.example/', 'https://c.example/', 'https://d.example/'


def miss(address, channel='stops', cause='unexplained'): return {'address': address, 'channel': channel, 'i': 0, 'cause': cause}


def row(address, ok, cls='unexplained', channel='stops', kind='fleet-vs-passive'): return {'address': address, 'channel': channel, 'kind': kind, 'ok': ok, 'class': 'agree' if ok else cls}


def make_round(root, status, misses, units=1000):
    folder = os.path.join(root, 'held-out', BUILD, READING)
    os.makedirs(folder)
    with open(os.path.join(folder, 'misses.json'), 'w') as f: json.dump({'status': {a: {'status': s} for a, s in status.items()}, 'units': {}, 'misses': misses}, f)
    with open(os.path.join(folder, 'rates.json'), 'w') as f: json.dump({'headline': {'agreed': 0, 'units': units}}, f)


class FailedWalk(unittest.TestCase):
    def test_a_page_whose_walk_a_probe_of_ours_failed_on_recovers_nothing(self):
        status = {'status': 'comparable', 'failedProbes': {'focusOrder': {'step': 's', 'message': 'm'}}}
        self.assertEqual(r.new_by_page({'status': {A: status}, 'rows': []}), ({}, {}))


class Rescoring(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.TemporaryDirectory(); self.addCleanup(self.dir.cleanup)
        make_round(self.dir.name, {A: 'comparable', B: 'comparable', C: 'no passive reading'},
                   [miss(A)] * 30 + [miss(B)] * 5 + [miss(A, cause='page moved'), miss(A, channel='links'), miss(B, cause='page state')])

    def rescore(self, agreement): return r.rescore(self.dir.name, BUILD, READING, {'status': {a: {'status': s} for a, s in agreement['status'].items()}, 'rows': agreement['rows']})

    def test_the_class_is_the_unexplained_misses_of_the_stops_of_the_pages_the_round_compared(self):
        found = self.rescore({'status': {}, 'rows': []})
        self.assertEqual((found['before'], found['after'], found['units'], found['bar']), (35, 35, 1000, 20.0))

    def test_a_page_read_again_has_its_new_unexplained_stops_in_place_of_the_committed_ones(self):
        found = self.rescore({'status': {A: 'comparable'}, 'rows': [row(A, False)] * 3 + [row(A, True)] * 20 + [row(A, False, 'no counterpart'), row(A, False, channel='links')]})
        self.assertEqual((found['before'], found['after']), (35, 8))
        self.assertEqual(found['pages'], [{'address': A, 'was': 30, 'now': 3, 'stopsScored': 24}])
        self.assertEqual(found['notRead'], [B])

    def test_a_page_the_round_did_not_compare_is_told_apart_and_is_in_no_share(self):
        found = self.rescore({'status': {C: 'comparable'}, 'rows': [row(C, False)] * 9})
        self.assertEqual((found['before'], found['after']), (35, 35))
        self.assertEqual(found['newlyCompared'], [{'address': C, 'now': 9, 'stopsScored': 9}])

    def test_a_page_that_is_not_comparable_now_keeps_its_committed_rows(self):
        found = self.rescore({'status': {A: 'other page state'}, 'rows': [row(A, False)] * 3})
        self.assertEqual((found['before'], found['after'], found['pages']), (35, 35, []))

    def test_rows_that_are_not_a_reading_of_the_fleet_against_the_prediction_are_not_counted(self):
        found = self.rescore({'status': {A: 'comparable'}, 'rows': [row(A, False, kind='passive-vs-passive')] * 4 + [row(A, False, kind='fleet-differs')] * 2 + [row(A, False, kind='page-state')]})
        self.assertEqual(found['after'], 5)

    def test_the_text_says_over_or_under_two_percent_before_and_after(self):
        found = self.rescore({'status': {A: 'comparable'}, 'rows': [row(A, False)] * 3})
        self.assertIn('35 of 1000 units = 3.50% as committed (over 2% = 20.0); 8 = 0.80% with the pages read again (under)', r.text(found))

    def test_the_bar_is_two_percent_of_the_committed_units_and_a_count_on_it_is_not_over(self):
        found = self.rescore({'status': {A: 'comparable', B: 'comparable'}, 'rows': [row(A, False)] * 15 + [row(B, False)] * 5})
        self.assertEqual(found['after'], 20)
        self.assertIn('(under)', r.text(found))


if __name__ == '__main__':
    unittest.main()
