"""python3 -m unittest discover -s middleware/agreement -t middleware/agreement -p 'test_a11_1236_form_fields_and_lists.py'   (from the repository root)

A11-1236: a sweep's census counts form fields and lists, so an empty list of either from a walk that did not finish is not read as the page's."""
import os, sys, types, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import quiet_monitoring  # noqa: E402,F401
from without_host_records import setUpModule, tearDownModule      # noqa: E402,F401  (unittest calls them)
sys.path.insert(0, os.path.join(HERE, '..', 'runtime'))
import own_page
from sweeper import census_of
from test_own_page import NONE, cut, prediction

FOUR = {'heading': 0, 'link': 0, 'graphic': 0, 'landmark': 0}


class TheCensus(unittest.TestCase):
    def test_it_adds_the_form_fields_and_lists_of_the_trees_roles(self):
        roles = {'button': 2, 'textField': 1, 'spinButton': 1, 'list': 3, 'listItem': 9, 'link': 4}
        doc = types.SimpleNamespace(census=lambda: {**FOUR, 'link': 4, 'roles': roles})
        self.assertEqual(census_of(doc), {**FOUR, 'link': 4, 'formField': 4, 'list': 3})


class TheCheck(unittest.TestCase):
    def test_an_empty_list_of_a_cut_short_walk_is_refused_where_the_census_counts_some(self):
        for kind, counted in (('formFields', 'formField'), ('lists', 'list')):
            refused = own_page.contradicts(prediction(NONE, {**FOUR, 'link': 0, counted: 4}, cutShort=cut('the time ran out', kind)))
            self.assertEqual(refused, [f'no {kind}, from a walk that did not finish (the time ran out), on a page whose tree holds 4'])

    def test_it_is_accepted_where_the_census_counts_none_or_is_from_before(self):
        for census in ({**FOUR, 'formField': 0, 'list': 0}, FOUR):
            self.assertEqual(own_page.contradicts(prediction(NONE, census, cutShort=cut('r', 'formFields', 'lists'))), [])

    def test_the_sweep_is_chosen_by_the_four_counts_it_was_chosen_by(self):
        empty = {'trigger': 'load', 'lists': {}, 'census': {**FOUR, 'formField': 1, 'list': 1}}      # nothing of the four: a document that is not the page yet
        page = {'trigger': 'load', 'lists': {}, 'census': {**FOUR, 'link': 1}}
        self.assertIs(own_page.chosen_sweep({'sweeps': [empty, page]}), page)


if __name__ == '__main__': unittest.main()
