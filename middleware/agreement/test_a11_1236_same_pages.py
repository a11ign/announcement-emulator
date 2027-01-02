"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_a11_1236_same_pages.py'   (from the repository root)

A11-1236: the spread bar compares the two runs over the pages both compared."""
import os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import quiet_monitoring  # noqa: E402,F401
from without_host_records import setUpModule, tearDownModule      # noqa: E402,F401  (unittest calls them)
import round as rnd
import round2_records as r2
import test_round, test_round2_records

A, B, C = 'https://a.example/', 'https://b.example/', 'https://c.example/'


def units(page, agreed, of): return [test_round.row(page, 'links', i, 'x', 'x' if i < agreed else 'y') for i in range(of)]


def read(*rows): return test_round.reading(list(rows))


class SpreadOf(unittest.TestCase):
    def test_each_run_is_counted_over_the_shared_pages_and_the_others_are_named(self):
        got = rnd.spread_of(read(*units(A, 8, 10), *units(B, 0, 5)), read(*units(A, 7, 10), *units(C, 5, 5)))
        self.assertEqual(got, {'pages': 1, 'first': {'agreed': 8, 'units': 10}, 'second': {'agreed': 7, 'units': 10}, 'onlyFirst': [B], 'onlySecond': [C]})

    def test_with_every_page_shared_the_sums_are_the_headline(self):
        first = read(*units(A, 8, 10), *units(B, 1, 5))
        got = rnd.spread_of(first, first)
        self.assertEqual((got['first']['agreed'], got['first']['units']), rnd.cs.headline(first))

    def test_rates_json_holds_it_where_there_is_a_second_run(self):
        first = read(*units(A, 8, 10))
        self.assertEqual(rnd.rates_of(first, [], True, second=first)['spread']['pages'], 1)
        self.assertNotIn('spread', rnd.rates_of(first, [], True))


class TheBar(test_round2_records.Base):
    CHROMIUM, figure = test_round2_records.Bars.CHROMIUM, test_round2_records.Bars.figure

    def with_spread(self, spread):
        r2.pack(self.records, self.round)
        self.figure('devtools-linux', 900, 1000, (800, 1000))      # the whole figures are 10 points apart
        path = os.path.join(self.round, 'held-out', self.CHROMIUM, 'devtools-linux', 'rates.json')
        self.write(path, {**r2.load(path), 'spread': spread})
        bar = r2.bars(self.round)[0]
        return bar, r2.reading_lines(bar)

    def test_the_same_rate_on_the_shared_pages_meets_the_bar_and_the_line_names_what_was_left_out(self):
        bar, lines = self.with_spread({'pages': 18, 'first': {'agreed': 854, 'units': 1000}, 'second': {'agreed': 853, 'units': 1000}, 'onlyFirst': [A, B], 'onlySecond': [C]})
        self.assertTrue(bar['spreadMet'])
        self.assertEqual(lines[-3:], ['  spread: over the 18 pages both runs compared, first run 85.4% (854 of 1000), second run 85.3% (853 of 1000): 0.1 points against 2: met',
                                      f'    left out of the spread, compared by the first run alone: {A}, {B}', f'    left out of the spread, compared by the second run alone: {C}'])

    def test_a_spread_over_the_bar_on_the_shared_pages_is_a_finding(self):
        bar, lines = self.with_spread({'pages': 2, 'first': {'agreed': 9, 'units': 10}, 'second': {'agreed': 8, 'units': 10}, 'onlyFirst': [], 'onlySecond': []})
        self.assertFalse(bar['spreadMet'])
        self.assertEqual(lines[-1], '  finding: the figure moved by 10.0 points between the two runs of the same build on the same pages, more than 2')

    def test_with_no_shared_page_the_bar_is_not_met_and_says_why(self):
        nothing = {'agreed': 0, 'units': 0}
        bar, lines = self.with_spread({'pages': 0, 'first': nothing, 'second': nothing, 'onlyFirst': [A], 'onlySecond': [B]})
        self.assertFalse(bar['spreadMet'])
        self.assertIn('  spread: no page was compared by both runs: not met', lines)


if __name__ == '__main__': unittest.main()
