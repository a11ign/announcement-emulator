import unittest
import page_counts


class PageCounts(unittest.TestCase):
    def test_counts_only_fleet_vs_passive_rows_by_page(self):
        rows = [
            {'kind': 'fleet-vs-passive', 'address': 'a', 'ok': True},
            {'kind': 'fleet-vs-passive', 'address': 'a', 'ok': False},
            {'kind': 'fleet-vs-passive', 'address': 'b', 'ok': True},
            {'kind': 'page-state', 'address': 'b', 'ok': False},
            {'kind': 'fleet-differs', 'address': 'c', 'ok': False},
        ]
        self.assertEqual(page_counts.page_counts(rows), {'a': {'units': 2, 'agreed': 1}, 'b': {'units': 1, 'agreed': 1}})


if __name__ == '__main__': unittest.main()
