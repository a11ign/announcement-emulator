"""A11-824: coverage and the set-aside patterns. python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_set_aside.py'   (from the repository root)"""
import json, os, sys, tempfile, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import set_aside


def row(kind, channel='links', address='http://capture-host:1/', ok=True):
    return {'kind': kind, 'channel': channel, 'address': address, 'ok': ok, 'expected': 'page text'}


ROWS = [row('fleet-vs-passive'), row('fleet-vs-passive', ok=False), row('page-state'), row('page-state'), row('fleet-differs', 'headings'), row('unfinished-sweep', 'graphics'), row('not-reached', 'stops'),
        row('fleet-vs-fleet'), row('passive-vs-passive')]


def pattern(name, match, units): return {'id': name, 'match': match, 'units': units}


class Coverage(unittest.TestCase):
    def test_every_kind_of_unit_is_counted_and_the_other_rows_are_not(self):
        found = set_aside.coverage({'160': ROWS})
        self.assertEqual(found['readings']['160'], {'inFigure': 2, 'all': 7, 'agreed': 1, 'byKind': {'fleet-differs': 1, 'not-reached': 1, 'page-state': 2, 'unfinished-sweep': 1},
                                                    'byChannel': {'graphics': 1, 'headings': 1, 'links': 2, 'stops': 1}})

    def test_a_group_is_a_page_a_channel_a_kind_and_a_count_with_no_page_text(self):
        groups = set_aside.coverage({'160': ROWS})['groups']
        self.assertIn({'reading': '160', 'page': 'http://capture-host:1/', 'channel': 'links', 'kind': 'page-state', 'units': 2}, groups)
        self.assertEqual(sum(g['units'] for g in groups), 5)
        self.assertNotIn('page text', json.dumps(groups))


class Check(unittest.TestCase):
    covered = set_aside.coverage({'160': ROWS})
    state = pattern('state', [{'kind': 'page-state'}], {'160': 2})
    rest = pattern('rest', [{'kind': 'fleet-differs'}, {'kind': 'unfinished-sweep'}, {'kind': 'not-reached'}], {'160': 3})

    def test_patterns_that_hold_every_group_once_pass(self):
        self.assertEqual(set_aside.problems(self.covered, [self.state, self.rest]), [])

    def test_a_group_in_no_pattern_fails(self):
        self.assertTrue(any('is in 0 patterns' in p for p in set_aside.problems(self.covered, [self.state])))

    def test_a_group_in_two_patterns_fails(self):
        again = pattern('again', [{'channel': 'links'}], {'160': 2})
        self.assertTrue(any('is in 2 patterns' in p for p in set_aside.problems(self.covered, [self.state, self.rest, again])))

    def test_a_pattern_that_states_other_units_than_its_groups_fails(self):
        wrong = pattern('state', [{'kind': 'page-state'}], {'160': 1})
        found = set_aside.problems(self.covered, [wrong, self.rest])
        self.assertTrue(any('pattern state says' in p for p in found))
        self.assertTrue(any('not 7 - 2' in p for p in found))

    def test_an_empty_or_unknown_match_holds_nothing(self):
        for match in ([{}], [{'text': 'x'}]):
            self.assertFalse(set_aside.matches(pattern('p', match, {}), self.covered['groups'][0]), match)

    def test_the_command_checks_a_results_folder(self):
        with tempfile.TemporaryDirectory() as d:
            with open(os.path.join(d, 'agreement.json'), 'w') as f: json.dump({'rows': ROWS}, f)
            self.assertEqual(set_aside.main(['coverage', os.path.join(d, 'coverage.json'), f"160={os.path.join(d, 'agreement.json')}"]), 0)
            for patterns, status in (([self.state, self.rest], 0), ([self.state], 1)):
                with open(os.path.join(d, 'set-aside.json'), 'w') as f: json.dump({'patterns': patterns}, f)
                self.assertEqual(set_aside.main(['check', d]), status)


if __name__ == '__main__': unittest.main()
