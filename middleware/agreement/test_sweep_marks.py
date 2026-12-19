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


class Missing(unittest.TestCase):
    full = {'diagnostics': [{'event': 'sweep', 'type': k, 'forward': 'tail'} for k in sm.LEAF]}

    def test_two_passes_with_all_four_marks_lack_nothing(self):
        self.assertEqual(sm.missing({'f1': self.full, 'f2': self.full}), [])

    def test_a_page_with_no_fleet_record_lacks_both_passes(self):
        self.assertEqual(sm.missing({}), ['no fleet record of pass f1', 'no fleet record of pass f2'])

    def test_a_pass_without_a_leaf_mark_names_it(self):
        bare = {'diagnostics': [d for d in self.full['diagnostics'] if d['type'] != 'link']}
        self.assertEqual(sm.missing({'f1': self.full, 'f2': bare}), ['pass f2 has no link sweep mark'])

    def test_main_exits_1_on_a_port_the_fleet_has_no_record_of(self):
        import io, contextlib, tempfile, tarfile, os
        with tempfile.TemporaryDirectory() as d:
            tar = os.path.join(d, 'r.tar.gz'); tarfile.open(tar, 'w:gz').close()
            with contextlib.redirect_stdout(io.StringIO()) as out: code = sm.main([d, tar, '18999'])
        self.assertEqual(code, 1); self.assertIn('MISSING', out.getvalue())


if __name__ == '__main__': unittest.main()
