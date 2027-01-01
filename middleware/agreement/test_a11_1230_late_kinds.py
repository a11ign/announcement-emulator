"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement   (from the repository root)

A11-1230: the kinds of list begun later than the box began them, counted in a reading's output."""
import base64, json, os, sys, tempfile, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import late_kinds, only_pages


def report(kind_ages, **planned):
    body = base64.b64encode(json.dumps({'sweeps': [{'trigger': 'load'}, {'trigger': 'asked', 'planned': {'kindAges': kind_ages, **planned}}]}).encode()).decode()
    return {'suites': [{'specs': [{'title': 'keyboard walk of http://x:18100/', 'tests': [{'results': [{'attachments': [{'name': 'predicted-nvda-speech.json', 'body': body}]}]}]}]}]}


class Late(unittest.TestCase):
    def test_a_kind_over_the_tolerance_is_counted_with_both_ages(self):
        self.assertEqual(late_kinds.said(report({'heading': [30_400, 51_100], 'link': [60_000, 60_100]})),
                         "lists begun late: 1 of 2 kinds, on 1 pages (the box's age -> the walk's)\n  18100: heading 30.4 -> 51.1 s")

    def test_a_page_walked_twice_is_named_as_not_counted(self):
        said = late_kinds.said(report({'heading': [30_400, 30_400]}, listedAgain=True))
        self.assertEqual(said.splitlines()[-1], '  not counted: a second walk, which waits for no age, on 1 pages (18100)')

    def test_an_only_readings_output_counts_each_builds(self):
        with tempfile.TemporaryDirectory() as folder:
            os.makedirs(os.path.join(folder, '160'))
            with open(os.path.join(folder, '160', 'report.json'), 'w', encoding='utf-8') as f: json.dump(report({'heading': [30_400, 51_100]}), f)
            lines = only_pages.late_lines(folder, ['160'])
        self.assertTrue(lines[1].startswith('160: lists begun late: 1 of 1 kinds'), lines)

    def test_a_reading_that_walked_at_no_age_says_nothing(self):
        self.assertEqual(late_kinds.said({'suites': []}), '')


if __name__ == '__main__': unittest.main()
