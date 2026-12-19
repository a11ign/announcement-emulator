import unittest
import sweep_marks as sm


class MarksEqual(unittest.TestCase):
    fleet = {'link': {'forward': 'tail', 'prevStop': 'exhausted', 'nextStop': 'exhausted'}}

    def test_equal_marks_differ_in_nothing_and_extra_fields_are_not_read(self):
        mine = {'link': {'forward': 'tail', 'prevStop': 'exhausted', 'nextStop': 'exhausted', 'prevStopPhrase': 'x'}}
        self.assertEqual(sm.marks_equal(mine, self.fleet), {})

    def test_a_forward_walk_that_is_not_the_fleets_is_named_with_both_values(self):
        mine = {'link': {'forward': 'fromHere', 'prevStop': 'exhausted', 'nextStop': 'exhausted'}}
        self.assertEqual(sm.marks_equal(mine, self.fleet), {'link': {'forward': ('fromHere', 'tail')}})

    def test_a_sweep_foresay_has_no_mark_of_differs_in_all_three_fields(self):
        self.assertEqual(set(sm.marks_equal({}, self.fleet)['link']), set(sm.FIELDS))

    def test_the_fleets_marks_are_the_leaf_sweeps_of_its_diagnostics_only(self):
        capture = {'diagnostics': [{'event': 'sweep', 'type': 'link', 'forward': 'tail', 'prevStop': 'exhausted', 'nextStop': 'cap'}, {'event': 'sweep', 'type': 'list', 'forward': 'fromHere'}, {'event': 'other'}]}
        self.assertEqual(sm.fleet_marks(capture), {'link': {'forward': 'tail', 'prevStop': 'exhausted', 'nextStop': 'cap'}})


if __name__ == '__main__': unittest.main()
