"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement   (from the repository root)

A11-1230: the kinds of list begun later than the box began them, counted in a reading's output."""
import base64, json, os, sys, tempfile, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import late_kinds, only_pages


def report(kind_ages, **planned):
    body = base64.b64encode(json.dumps({'sweeps': [{'trigger': 'load'}, {'trigger': 'asked', 'planned': {'kindAges': kind_ages, **planned}}]}).encode()).decode()
    return {'suites': [{'specs': [{'title': 'keyboard walk of http://x:18100/', 'tests': [{'results': [{'attachments': [{'name': 'predicted-nvda-speech.json', 'body': body}]}]}]}]}]}


class Late(unittest.TestCase):
    def test_a_kind_100_ms_or_more_after_its_age_is_counted_with_both_ages(self):
        self.assertEqual(late_kinds.said(report({'heading': [30_400, 51_100], 'link': [60_000, 60_100], 'list': [61_000, 61_099]})).splitlines(),
                         ["lists begun late: 2 of 3 kinds, on 1 pages (the box's age -> the walk's); no age: second walk, 0 kinds on 0 pages",
                          '  18100: heading 30.4 -> 51.1 s, link 60.0 -> 60.1 s'])

    def test_the_kinds_taken_from_a_second_walk_are_named_beside_the_late_ones(self):
        """The headings and the links ended on their steps, so those two lists alone are the second walk's (A11-1252)."""
        walks = {'heading': {'prevStop': 'budget', 'nextStop': 'end'}, 'link': {'prevStop': 'end', 'nextStop': 'cap'}, **{kind: {'prevStop': 'end', 'nextStop': 'end'} for kind in ('landmark', 'graphic', 'list')}}
        said = late_kinds.said(report({'heading': [30_400, 51_100]}, listedAgain=True, walks=walks))
        self.assertEqual(said.splitlines(), ["lists begun late: 1 of 1 kinds, on 1 pages (the box's age -> the walk's); no age: second walk, 2 kinds on 1 pages",
                                             '  18100: heading 30.4 -> 51.1 s; no age: second walk, 2 kinds (heading, link)'])

    def test_a_page_with_no_late_kind_still_says_its_second_walk(self):
        said = late_kinds.said(report({'link': [60_000, 60_000]}, listedAgain=True, walks={'link': {'prevStop': 'budget', 'nextStop': 'end'}}))
        self.assertEqual(said.splitlines()[-1], '  18100: no age: second walk, 1 kinds (link)')

    def test_an_only_readings_output_counts_each_builds(self):
        with tempfile.TemporaryDirectory() as folder:
            os.makedirs(os.path.join(folder, '160'))
            with open(os.path.join(folder, '160', 'report.json'), 'w', encoding='utf-8') as f: json.dump(report({'heading': [30_400, 51_100]}), f)
            lines = only_pages.late_lines(folder, ['160'])
        self.assertTrue(lines[1].startswith('160: lists begun late: 1 of 1 kinds'), lines)

    def test_a_reading_that_walked_at_no_age_says_nothing(self):
        self.assertEqual(late_kinds.said({'suites': []}), '')


if __name__ == '__main__': unittest.main()