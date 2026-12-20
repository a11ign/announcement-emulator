"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement   (from the repository root)

tab_stop_causes.py on misses made up for each cause, on the re-pairing of a shifted run, and on round two's committed records."""
import os, sys, unittest
from urllib.parse import urlsplit

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import tab_stop_causes as t      # noqa: E402

ROUND = os.path.join(HERE, '..', 'results', 'agreement-round-2')
ROUND3 = os.path.join(HERE, '..', 'results', 'agreement-round-3')
PAGE = 'https://a.example/'


def unit(expected, predicted=None, address=PAGE, i=0, lost=0, group=None, build='160', reading='devtools-linux'):
    return {'group': group or (t.UNEXPLAINED if predicted else t.NO_COUNTERPART), 'build': build, 'reading': reading, 'address': address, 'i': i, 'expected': expected, 'predicted': predicted, 'lost': lost}


def on_host(address, host):
    """Whether `address` is a page on `host` (with or without `www.`), by its hostname and not by a substring of the URL."""
    return (urlsplit(address).hostname or '').removeprefix('www.') == host


def of_cause_on_host(units, cause, host):
    """The units of `cause` whose page is on `host`, chosen by `on_host`."""
    return [u for u in units if u['cause'] == cause and on_host(u['address'], host)]


def rows_of_round(number): return [row for row in (*t.WHERE, *t.OTHER) if row.round == number]


def stops_named(row, units):
    """The stops of `units` that this very row (page and words) named."""
    return {u['i'] for u in units if row.page in u['address'] and u['why'] == row.why}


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

    def test_a_row_names_only_the_units_of_its_own_round(self):
        ucas = dict(address='https://www.ucas.com/', i=39)
        self.assertEqual(one('Featured, list item, focused', 'list item, focused', **ucas)[1], 'other')
        found, = t.attribute([{**unit('Featured, list item, focused', 'list item, focused', **ucas), 'round': 3}])
        self.assertEqual(found['cause'], 'name on focus')

    def test_the_steady_rounds_rows_name_its_pages_only_and_are_the_causes_a11_740_found(self):
        steady = rows_of_round(t.STEADY)
        self.assertTrue(steady and all(row.page.startswith('capture-host:') for row in steady))
        box = dict(address='http://capture-host:18167/', i=12, round=t.STEADY)
        found, = t.attribute([{**unit('Open Christmas category, button, focused, off screen', 'Open Christmas category, button, focused', **{k: v for k, v in box.items() if k != 'round'}), 'round': t.STEADY}])
        self.assertEqual((found['cause'], found['cause'] in t.FIXED), ('empty box off screen', True))
        self.assertEqual(one('Open Christmas category, button, focused, off screen', 'Open Christmas category, button, focused', address='http://capture-host:18167/', i=12)[1], 'off screen on focus')

    def test_a_folder_names_its_round(self):
        self.assertEqual(t.round_of('/x/results/agreement-round-3'), 3)
        self.assertEqual(t.round_of('/x/scored/frozen-pages-1920x1080-steady'), t.STEADY)
        with self.assertRaises(SystemExit): t.round_of('/x/somewhere-else')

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
        for row in rows_of_round(2):
            with self.subTest((row.cause, row.page)): self.assertEqual(sorted(row.stops - stops_named(row, self.units)), [])

    def test_the_write_up_holds_the_tables_the_script_prints(self):
        with open(os.path.join(HERE, '..', 'results', 'tab-stop-causes', 'README.md'), encoding='utf-8') as f: written = f.read()
        self.assertIn(t.text(self.units), written)


class Round3(unittest.TestCase):
    """A11-622: the units of round 3's two groups (A11-612), each with one cause and, where it is `other`, a row that says what is seen of it."""
    @classmethod
    def setUpClass(cls):
        cls.units = t.attribute(t.units_of(ROUND3))
        cls.round2 = t.attribute(t.units_of(ROUND))

    def test_the_units_are_the_325_and_153_of_the_write_up(self):
        self.assertEqual(len(self.units), 325 + 153)
        self.assertEqual(sum(u['group'] == t.UNEXPLAINED for u in self.units), 325)
        self.assertEqual(sum(u['group'] == t.NO_COUNTERPART for u in self.units), 153)

    def test_every_unit_has_a_cause_of_the_closed_list_and_an_other_unit_says_what_is_seen_of_it(self):
        self.assertTrue(all(u['cause'] in t.CAUSES for u in self.units))
        self.assertEqual([(u['address'], u['i']) for u in self.units if u['cause'] == 'other' and not u['why']], [])

    def test_a_row_of_round_3_names_a_unit_of_round_3_and_none_of_round_2(self):
        for row in rows_of_round(3):
            with self.subTest((row.cause, row.page)):
                self.assertEqual(sorted(row.stops - stops_named(row, self.units)), [])
                self.assertEqual(stops_named(row, self.round2), set())

    def test_a_page_is_on_a_host_by_its_hostname_and_not_by_a_substring_of_its_url(self):
        self.assertTrue(on_host('https://www.ucas.com/undergraduate', 'ucas.com'))
        self.assertTrue(on_host('https://ucas.com/', 'ucas.com'))
        for elsewhere in ('https://ucas.com.evil.example/', 'https://evil.example/?next=ucas.com', 'https://notucas.com/', 'https://evil.example/ucas.com/'):
            with self.subTest(elsewhere): self.assertFalse(on_host(elsewhere, 'ucas.com'))

    def test_the_units_of_a_cause_on_a_host_leave_out_a_page_that_only_names_the_host_in_its_url(self):
        units = [{'cause': 'name on focus', 'address': a} for a in ('https://www.ucas.com/a', 'https://ucas.com.evil.example/', 'https://evil.example/?next=ucas.com')]
        units.append({'cause': 'other', 'address': 'https://www.ucas.com/b'})
        self.assertEqual([u['address'] for u in of_cause_on_host(units, 'name on focus', 'ucas.com')], ['https://www.ucas.com/a'])

    def test_the_list_items_that_have_a_name_only_while_focused_are_the_name_on_focus_cause(self):
        hostile = [{'cause': 'name on focus', 'address': a, 'expected': 'list item', 'group': t.UNEXPLAINED} for a in ('https://ucas.com.evil.example/', 'https://evil.example/?next=ucas.com')]
        named = of_cause_on_host(self.units + hostile, 'name on focus', 'ucas.com')   # the corpus holds no hostile address, so these two show a substring selection here
        self.assertEqual(len(named), 56)
        self.assertTrue(all('list item' in u['expected'] and u['group'] == t.UNEXPLAINED for u in named))

    def test_the_causes_of_the_325_are_the_ones_the_write_up_counts(self):
        counted = {c: sum(u['group'] == t.UNEXPLAINED and u['cause'] == c for u in self.units) for c in t.CAUSES}
        self.assertEqual({c: n for c, n in counted.items() if n},
                         {'off screen on focus': 128, 'lost focus move': 82, 'name on focus': 60, 'content differs': 33, 'left open': 16, 'other': 6})

    def test_the_write_up_holds_the_tables_the_script_prints(self):
        with open(os.path.join(HERE, '..', 'results', 'round-3-causes', 'a11-622-tab-stops.md'), encoding='utf-8') as f: written = f.read()
        self.assertIn(t.text(self.units), written)


if __name__ == '__main__': unittest.main()
