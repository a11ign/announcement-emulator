"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement   (from the repository root)

A11-1230: the kinds of list begun later than the box began them, counted in a reading's output."""
import base64, json, os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import late_kinds


def report(kind_ages):
    body = base64.b64encode(json.dumps({'sweeps': [{'trigger': 'load'}, {'trigger': 'asked', 'planned': {'kindAges': kind_ages}}]}).encode()).decode()
    return {'suites': [{'specs': [{'title': 'keyboard walk of http://x:18100/', 'tests': [{'results': [{'attachments': [{'name': 'predicted-nvda-speech.json', 'body': body}]}]}]}]}]}


class Late(unittest.TestCase):
    def test_a_kind_over_the_tolerance_is_counted_with_both_ages(self):
        self.assertEqual(late_kinds.said(report({'heading': [30_400, 51_100], 'link': [60_000, 60_100]})),
                         "lists begun late: 1 of 2 kinds, on 1 pages (the box's age -> the walk's)\n  18100: heading 30.4 -> 51.1 s")

    def test_a_reading_that_walked_at_no_age_says_nothing(self):
        self.assertEqual(late_kinds.said({'suites': []}), '')


if __name__ == '__main__': unittest.main()
