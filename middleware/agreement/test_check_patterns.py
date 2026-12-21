import json, os, tempfile, unittest
import check_patterns as cp


def miss(i, page='p1', channel='links', reading='160/devtools-linux'): return {'reading': reading, 'page': page, 'channel': channel, 'index': i}


def pattern(id, misses, **over):
    pages = len({m['page'] for m in misses})
    readings = {}
    for m in misses: readings[m['reading']] = readings.get(m['reading'], 0) + 1
    return {'id': id, 'name': id, 'count': len(misses), 'pages': pages, 'readings': readings, 'misses': misses, 'tickets': ['A11-1'], **over}


RAW = {('160/devtools-linux', 'p1', 'links', 0), ('160/devtools-linux', 'p1', 'links', 1), ('160/devtools-linux', 'p2', 'stops', 0)}


class Check(unittest.TestCase):
    def test_every_miss_in_one_pattern_is_clean(self):
        self.assertEqual(cp.check(RAW, [pattern('A', [miss(0), miss(1)]), pattern('B', [miss(0, 'p2', 'stops')])]), [])

    def test_a_miss_in_no_pattern_fails(self):
        problems = cp.check(RAW, [pattern('A', [miss(0)]), pattern('B', [miss(0, 'p2', 'stops')])])
        self.assertEqual(problems, ["a miss is in no pattern: ('160/devtools-linux', 'p1', 'links', 1)"])

    def test_a_miss_in_two_patterns_fails(self):
        problems = cp.check(RAW, [pattern('A', [miss(0), miss(1)]), pattern('B', [miss(1), miss(0, 'p2', 'stops')])])
        self.assertEqual(len(problems), 1)
        self.assertIn('is in A and in B', problems[0])

    def test_a_miss_named_twice_in_one_pattern_fails(self):
        problems = cp.check(RAW, [pattern('A', [miss(0), miss(0), miss(1)], count=2, readings={'160/devtools-linux': 2}), pattern('B', [miss(0, 'p2', 'stops')])])
        self.assertEqual(problems, ["A names ('160/devtools-linux', 'p1', 'links', 0) 2 times"])

    def test_a_miss_that_no_reading_has_fails(self):
        problems = cp.check(RAW, [pattern('A', [miss(0), miss(1), miss(9)]), pattern('B', [miss(0, 'p2', 'stops')])])
        self.assertEqual(problems, ["A names a miss that no reading has: ('160/devtools-linux', 'p1', 'links', 9)"])

    def test_a_wrong_count_pages_or_reading_total_fails(self):
        base = [pattern('B', [miss(0, 'p2', 'stops')])]
        for field, value in (('count', 5), ('pages', 4), ('readings', {'160/devtools-linux': 7})):
            problems = cp.check(RAW, [pattern('A', [miss(0), miss(1)], **{field: value}), *base])
            self.assertEqual(len(problems), 1, field)

    def test_a_pattern_that_names_no_ticket_fails(self):
        for tickets in (None, [], ['a ticket'], 'A11-1', [1]):
            problems = cp.check(RAW, [pattern('A', [miss(0), miss(1)], tickets=tickets), pattern('B', [miss(0, 'p2', 'stops')])])
            self.assertEqual(problems, ["A names no list of ticket keys in `tickets`"], tickets)

    def test_raw_misses_reads_every_misses_json_of_every_reading(self):
        with tempfile.TemporaryDirectory() as results:
            for reading, rows in (('held-out/160/devtools-linux', [{'address': 'p1', 'channel': 'links', 'i': 0}]), ('held-out/160/devtools-macos', [{'address': 'p2', 'channel': 'stops', 'i': 3}])):
                os.makedirs(os.path.join(results, reading))
                with open(os.path.join(results, reading, 'misses.json'), 'w') as f: json.dump({'misses': rows}, f)
            self.assertEqual(cp.raw_misses(results), {('160/devtools-linux', 'p1', 'links', 0), ('160/devtools-macos', 'p2', 'stops', 3)})

    def test_a_reading_under_another_sides_folder_is_named_with_the_side(self):
        self.assertEqual(cp.reading_of(['held-out', '160', 'devtools-linux']), '160/devtools-linux')
        self.assertEqual(cp.reading_of(['live', 'held-out', '160', 'devtools-linux']), 'live:160/devtools-linux')
        self.assertIsNone(cp.reading_of(['units', 'x']))


if __name__ == '__main__': unittest.main()
