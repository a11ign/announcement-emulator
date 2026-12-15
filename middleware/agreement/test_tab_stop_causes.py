"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement   (from the repository root)

tab_stop_causes.py on misses made up for each cause, on the re-pairing of a shifted run, and on round two's committed records."""
import os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tab_stop_causes as t      # noqa: E402

ROUND = os.path.join(HERE, '..', 'results', 'agreement-round-2')
PAGE = 'https://a.example/'


def unit(expected, predicted=None, address=PAGE, i=0, lost=0, group=None, build='160', reading='devtools-linux'):
    return {'group': group or (t.UNEXPLAINED if predicted else t.NO_COUNTERPART), 'build': build, 'reading': reading, 'address': address, 'i': i, 'expected': expected, 'predicted': predicted, 'lost': lost}


def one(*args, **kwargs):
    found, = t.attribute([unit(*args, **kwargs)])
    return found['kind'], found['cause']


class Words(unittest.TestCase):
    """Each cause the two strings say by themselves. The strings are of the shapes round two's records hold."""
    CASES = (
        ('same page', 'Skip to content, link, focused, linked, same page', 'Skip to content, link, focused, linked'),
        ('off screen on focus', 'Feedback, button, focused, off screen', 'Feedback, button, focused'),
        ('off screen on focus', 'Skip to content, link, focused, linked, off screen, same page', 'Skip to content, link, focused, linked'),
        ('combo box position', 'Show per page, combo box, 25, focused, collapsed', 'Show per page, combo box, 25, focused, collapsed, 1 of 4'),
        ('placeholder repeated', 'Search Departments, edit, focused, blank', 'Search Departments, edit, focused, Search Departments, blank'),
        ('selected text', 'Receiving amount, edit, focused, selected 0.93', 'Receiving amount, edit, focused, 0.93'),
        ('visited', 'Match, link, focused, visited, linked, same page', 'Match, link, focused, linked'),
        ('opened by the focus', 'Search, combo box, focused, expanded, editable, blank', 'Search, combo box, focused, collapsed, editable, blank'),
    )

    def test_each_cause_is_named_from_the_words_and_is_the_same_control(self):
        for cause, expected, predicted in self.CASES:
            with self.subTest(expected): self.assertEqual(one(expected, predicted), ('b', cause))

    def test_a_cause_that_is_fixed_holds_only_units_that_differ_by_it_alone(self):
        for expected, predicted in (('Home, link, focused, linked, same page', 'Home, link, focused, linked, current page'),
                                    ('Show, combo box, 25, focused, collapsed', 'Show, combo box, 10, focused, collapsed, 1 of 4')):
            with self.subTest(expected): self.assertEqual(one(expected, predicted), ('b', 'other'))

    def test_another_name_or_another_description_is_another_control(self):
        self.assertEqual(one('our 479 partners, button, focused', 'Go to main content, link')[0], 'a')
        self.assertEqual(one('12 3 6, link, focused, linked, London', '12 3 6, link, focused, linked, New York')[0], 'a')


class Repairing(unittest.TestCase):
    def test_a_run_of_stops_that_differ_by_a_state_word_is_the_same_controls_and_not_their_neighbours(self):
        """The matcher sets each expected string beside the prediction of the stop before it."""
        units = [unit('HOME, link, focused, linked, off screen, Home', 'Skip to Search, link, focused, linked', i=2),
                 unit('VOA KOREAN, link, focused, linked, off screen', 'HOME, link, focused, linked, Home', i=3),
                 unit('VOA KURDISH, link, focused, linked, off screen', 'VOA KOREAN, link, focused, linked', i=4)]
        found = t.attribute(units)
        self.assertEqual([(u['kind'], u['cause'], u['shifted']) for u in found[:2]], [('b', 'off screen on focus', True), ('b', 'off screen on focus', True)])
        self.assertEqual(found[0]['twin'], 'HOME, link, focused, linked, Home')

    def test_a_prediction_of_another_reading_is_no_twin(self):
        units = [unit('HOME, link, focused, linked', 'Other, link'), unit('x, link', 'HOME, link, focused, linked, same page', build='159')]
        self.assertIsNone(t.attribute(units)[0]['twin'])

    def test_a_stop_with_no_counterpart_borrows_no_other_stops_prediction(self):
        """Nothing was said at it, so no rule about words can make it agree, however like it another miss's prediction is."""
        units = [unit('HOME, link, focused, linked, same page', i=13, lost=3), unit('VOA, link', 'HOME, link, focused, linked', i=14)]
        found = t.attribute(units)[0]
        self.assertEqual((found['kind'], found['cause'], found['twin']), ('c', 'lost focus move', None))

    def test_words_that_name_no_control_are_not_paired_across_the_walk(self):
        self.assertIsNone(t.twin_of(unit('button, focused', 'News, link'), ['button, focused, off screen']))


class Records(unittest.TestCase):
    def test_a_stop_with_no_counterpart_on_a_run_that_lost_events_is_a_lost_focus_move(self):
        self.assertEqual(one('News, link, focused, linked', lost=3), ('c', 'lost focus move'))

    def test_a_stop_with_no_counterpart_on_a_run_that_lost_none_is_left_unnamed(self):
        self.assertEqual(one('News, link, focused, linked'), ('c', 'other'))

    def test_a_row_of_the_table_is_read_before_the_words_and_says_why(self):
        found, = t.attribute([unit('Open Menu, button, focused, expanded', 'Open Menu, button, focused, collapsed', address='https://www.nps.gov/findapark/', i=10)])
        self.assertEqual(found['cause'], 'left open')
        self.assertIn('expanded', found['why'])

    def test_each_cause_only_a_row_can_tell_is_named_at_its_page_and_stop(self):
        for cause, page, stop in (('walk start', 'https://regex101.com/', 85), ('consent dialog', 'https://www.euronews.com/', 0),
                                  ('content differs', 'https://www.xe.com/currencyconverter/', 26), ('widget state', 'https://www.nps.gov/findapark/', 90)):
            with self.subTest(cause): self.assertEqual(one('a, link', 'b, link', address=page, i=stop), ('a', cause))

    def test_every_row_names_a_cause_of_the_closed_list(self):
        self.assertLessEqual({row.cause for row in (*t.WHERE, *t.OTHER)}, set(t.CAUSES))


class Committed(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.units = t.attribute(t.units_of(ROUND))

    def test_every_unit_of_the_two_groups_has_one_kind_and_one_cause(self):
        self.assertEqual(len(self.units), 317 + 304)
        self.assertEqual(sum(u['group'] == t.UNEXPLAINED for u in self.units), 317)
        self.assertTrue(all(u['kind'] in t.KINDS and u['cause'] in t.CAUSES for u in self.units))

    def test_the_units_are_the_ones_round2_records_counts_in_the_two_groups(self):
        counted = {g['group']: g['count'] for g in t.records.causes(ROUND)['groups']}
        for group in (t.UNEXPLAINED, t.NO_COUNTERPART):
            with self.subTest(group): self.assertEqual(sum(u['group'] == group for u in self.units), counted[group])

    def test_kind_c_is_the_group_with_no_counterpart(self):
        self.assertEqual(sum(u['kind'] == 'c' for u in self.units), 304)

    def test_every_stop_number_of_every_row_names_a_unit(self):
        """A wrong number would name nothing, or a unit an earlier row or the words had taken."""
        for row in (*t.WHERE, *t.OTHER):
            named = {u['i'] for u in self.units if row.page in u['address'] and u['why'] == row.why}
            with self.subTest((row.cause, row.page)): self.assertEqual(sorted(row.stops - named), [])

    def test_the_write_up_holds_the_tables_the_script_prints(self):
        with open(os.path.join(HERE, '..', 'results', 'tab-stop-causes', 'README.md'), encoding='utf-8') as f: written = f.read()
        self.assertIn(t.text(self.units), written)


if __name__ == '__main__': unittest.main()
