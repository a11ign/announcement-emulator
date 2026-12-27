"""The count of misses by rule and the check of the table of rules (A11-1048)."""
import pathlib, sys, unittest

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from check_rules import faults
from count_misses import rule_of, table

TABLE = (HERE.parents[2] / 'docs' / 'rules.md').read_text(encoding='utf-8')


def unit(fleet, ours, channel='stops', same_control=True):
    return {'fleet_text_1': fleet, 'foresay_text': ours, 'channel': channel, 'same_control': same_control,
            'fleet_says_off_screen': 'off screen' in (fleet or ''), 'foresay_says_off_screen': 'off screen' in (ours or '')}


class RuleOfAMiss(unittest.TestCase):
    def test_off_screen_said_by_one_side(self):
        self.assertEqual(rule_of(unit('A, link, off screen', 'A, link')), 'off-screen')
        self.assertEqual(rule_of(unit('A, link', 'A, link, off screen')), 'off-screen')

    def test_a_unit_one_side_lacks_is_the_listing_rule_of_its_kind(self):
        self.assertEqual(rule_of(unit('A, button, off screen', None, 'formFields')), 'field-listed')
        self.assertEqual(rule_of(unit(None, 'A, graphic', 'graphics')), 'graphic-listed')
        self.assertEqual(rule_of(unit('A, link', 'B, link', same_control=False)), 'stop-order')
        self.assertEqual(rule_of(unit('A, link, off screen', 'B, link', same_control=False)), 'stop-order')

    def test_the_word_that_differs_picks_the_rule(self):
        self.assertEqual(rule_of(unit('A, button, unavailable', 'A, button')), 'field-unavailable')
        self.assertEqual(rule_of(unit('A, heading, level 2', 'A, heading, level 3')), 'heading-level')
        self.assertEqual(rule_of(unit('A, link', 'A, clickable, link')), 'clickable')
        self.assertEqual(rule_of(unit('A, link', 'B, link')), 'name')

    def test_the_same_words(self):
        self.assertEqual(rule_of(unit('A, link, focused', 'A, focused, link')), 'stop-states')
        self.assertEqual(rule_of(unit('A, link', 'A, link')), 'no rule found')


class TableOfCounts(unittest.TestCase):
    def test_units_and_pages_of_each_rule_most_units_first_and_every_miss(self):
        a, b = ('owner', '160'), ('exam', '160')
        counts = {'name': {a: [(1, 'stops')]}, 'off-screen': {a: [(2, 'stops'), (2, 'links')], b: [(3, 'stops')]}}
        self.assertEqual(table(counts, [a, b]).splitlines()[2:], ['| off-screen | 2 on 1 | 1 on 1 |', '| name | 1 on 1 | 0 |', '| all | 3 on 2 | 1 on 1 |'])


class CheckOfTheTable(unittest.TestCase):
    def test_the_table_in_the_repository_passes(self):
        self.assertEqual(faults(TABLE), [])

    def test_a_row_without_a_line_in_either_source_fails(self):
        row = next(line for line in TABLE.splitlines() if line.startswith('| link-listed |'))
        for cited, column in (('`gecko.py:404`, `storage.cpp:973`', 'NVDA'), ('`win.cc:8248/8248`', 'Chromium')):
            broken = TABLE.replace(row, row.replace(cited, 'somewhere'))
            self.assertEqual(faults(broken), [f'link-listed: no file and line for {column}'])

    def test_none_is_refused_for_a_row_that_is_not_in_the_list(self):
        row = next(line for line in TABLE.splitlines() if line.startswith('| link-listed |'))
        broken = TABLE.replace(row, row.replace('`win.cc:8248/8248`', 'none: Chromium decides nothing of it'))
        self.assertEqual(faults(broken), ['link-listed: no file and line for Chromium'])

    def test_none_needs_a_reason(self):
        row = next(line for line in TABLE.splitlines() if line.startswith('| typed |'))
        broken = TABLE.replace(row, row.replace("none: the keys are the test's own", 'none:'))
        self.assertEqual(faults(broken), ['typed: no file and line for Chromium'])

    def test_no_row_may_say_none_for_nvda(self):
        row = next(line for line in TABLE.splitlines() if line.startswith('| typed |'))
        broken = TABLE.replace(row, row.replace('`speech.py:1473`', 'none: a reason'))
        self.assertEqual(faults(broken), ['typed: no file and line for NVDA'])

    def test_a_fourth_word_for_foresay_fails(self):
        row = next(line for line in TABLE.splitlines() if line.startswith('| link-listed |'))
        self.assertIn('not one of', faults(TABLE.replace(row, row.replace('| copies |', '| mostly |')))[0])

    def test_no_table_fails(self):
        self.assertEqual(faults('# nothing'), ['no table between the rules markers'])


if __name__ == '__main__': unittest.main()
