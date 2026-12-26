"""A11-740: a page's `load` is swept from what it had loaded when the test first pressed a key, whether or not the page went quiet before that.

A11-738's passes 2 and 3 read the same code and scored 96.3% and 97.1% on Chromium 160. On three pages (18182, 18112, 18145 of the frozen set) the difference was the state's end: in one reading the page's trees came less than
STATE_QUIET apart from its load to the end of the test, the state never went quiet, and the load was swept at the end from the tree after the test's last key (a form's fields hidden by the test's own focus: 5 of 32 form fields);
in the other a gap fell before the first key and the load was swept from what the page had. The trees the test's keys make (`why` has `keydown` or `keyup`, cdp.py) end the state, so that both give the same tree.
The scheduling is tested without NVDA, with the stand-ins of test_node_loss.py."""
import os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from predictor.predictor import Predictor
from test_empty_load_sweep import snapshot, root
from test_form_fields_links import StandInThatListsFormFields, loads_of
from test_node_loss import node


def form(t, fields, why=('mutation',), url='http://x/'):
    """A page that shows `fields` form fields (edit fields) and a link."""
    kinds = [('button', f'Field {n}') for n in range(fields)] + [('link', 'Home')]
    return snapshot([root(list(range(1, len(kinds) + 1)), url), *[node(ix, role, name) for ix, (role, name) in enumerate(kinds, 1)]], t, url=url, why=list(why))


class TheFirstKey(StandInThatListsFormFields):
    def setUp(self):
        super().setUp()
        self.records = []
        self.predictor = Predictor(self.records.append)

    def read(self, *snaps):
        for snap in snaps: self.predictor.on_snapshot(snap)
        self.predictor.finish()
        return loads_of(self.records)

    def test_a_page_that_never_went_quiet_is_swept_from_the_tree_before_the_first_key(self):
        """Trees 100 ms apart from the load to the end of the test: no gap of STATE_QUIET, as under a load that keeps the page's own timers close. The fields the test's focus hides are not in the sweep."""
        (load,) = self.read(form(1, 3), form(2, 3), form(3, 3, ('keydown', 'focusin')), form(4, 1, ('focusin', 'keydown', 'keyup')), form(5, 1, ('keyup',)))
        self.assertEqual((load['lists']['formFields'], load['tree']['seq'], load['trees'], load['endedBy']), (['Field 0', 'Field 1', 'Field 2'], 3, 3, 'finish'))      # the key's own read took nothing away: it is the last tree of the load

    def test_a_page_that_went_quiet_before_the_first_key_is_swept_from_the_same_tree(self):
        """The other reading of the same page: the same trees, with the gap before the key. The two sweeps list the same fields, as the ticket asks of two readings."""
        self.predictor.on_snapshot(form(1, 3)); self.predictor.on_snapshot(form(2, 3)); self.predictor.settle_states(2e12)
        for snap in (form(3, 3, ('keydown', 'focusin')), form(4, 1, ('focusin', 'keydown', 'keyup'))): self.predictor.on_snapshot(snap)
        self.predictor.finish()
        (load,) = loads_of(self.records)
        self.assertEqual((load['lists']['formFields'], load['tree']['seq'], load['endedBy']), (['Field 0', 'Field 1', 'Field 2'], 2, 'quiet'))

    def test_a_tree_the_test_made_does_not_open_the_load_again_after_the_state_was_over(self):
        loads = self.read(form(1, 3), form(2, 3), form(3, 3, ('keydown',)), form(4, 5, ('mutation',)))      # a widget that opens from the key: the test's, and neither the state's tree nor a late sweep
        self.assertEqual([r['lists']['formFields'] for r in loads], [['Field 0', 'Field 1', 'Field 2']])

    def test_a_page_that_draws_late_is_swept_alike_whether_its_late_tree_came_before_the_first_key_or_with_it(self):
        """18173 draws 20 more nodes 1.5 s after its load, and the test's first Tab comes about then: in one reading the late tree was read before the key (`observe`), in the other it was read for the key (`keydown`, `keyup`, no `focusin` yet). Both are the page as it loaded, and are swept alike (A11-740)."""
        before = self.read(form(1, 3, ('loadComplete',)), form(2, 5, ('observe',)), form(3, 5, ('focusin', 'keydown', 'keyup')), form(4, 1, ('focusin', 'keydown', 'keyup')))
        self.setUp()      # the second reading is of a runtime of its own
        with_key = self.read(form(1, 3, ('loadComplete',)), form(2, 5, ('keydown', 'keyup', 'mutation')), form(3, 5, ('focusin', 'keydown', 'keyup')), form(4, 1, ('focusin', 'keydown', 'keyup')))
        self.assertEqual([len(r['lists']['formFields']) for r in before], [5])
        self.assertEqual([len(r['lists']['formFields']) for r in with_key], [5])

    def test_a_key_tree_after_the_focus_moved_is_still_no_part_of_the_load(self):
        (load,) = self.read(form(1, 3), form(2, 3, ('focusin', 'keydown')), form(3, 1, ('keyup',)))
        self.assertEqual((len(load['lists']['formFields']), load['tree']['seq']), (3, 2))

    def test_a_first_key_read_that_took_fields_away_is_no_part_of_the_load(self):
        """The fields the test's own focus hides (18182's form): the read that came with the first key has fewer, and the load is swept from the tree before it."""
        (load,) = self.read(form(1, 3), form(2, 1, ('keydown', 'focusin')))
        self.assertEqual((len(load['lists']['formFields']), load['tree']['seq']), (3, 1))

    def test_a_page_with_no_key_is_swept_as_before_from_its_last_tree_when_the_run_ends(self):
        (load,) = self.read(form(1, 3), form(2, 4), form(3, 5))
        self.assertEqual((len(load['lists']['formFields']), load['tree']['seq'], load['trees'], load['endedBy']), (5, 3, 3, 'finish'))

    def test_the_first_tree_of_a_state_is_kept_even_if_a_key_made_it(self):
        """A route that a key (Enter on a link) made begins a state whose first tree has `keydown` in its reasons: that tree is the page the state is of."""
        (load,) = self.read(form(1, 2, ('keydown', 'mutation')), form(2, 2, ('keyup',)))
        self.assertEqual((load['tree']['seq'], load['endedBy']), (1, 'finish'))

    def test_a_route_a_key_made_is_swept_from_what_it_drew_after_the_key(self):
        """The first key is the test's, but a route is the page's: Enter on a link starts a state whose drawing comes after, and it is that the state is swept from (as before A11-740)."""
        self.predictor.on_snapshot(form(1, 2, ('installed',)))
        self.predictor.on_snapshot(form(2, 2, ('keydown',), 'http://x/law'))
        self.predictor.on_snapshot(form(3, 2, ('keyup',), 'http://x/law'))
        self.predictor.on_snapshot(form(4, 5, ('mutation',), 'http://x/law'))
        self.predictor.finish()
        route = [r for r in self.records if r['kind'] == 'sweep' and r['trigger'] == 'route']
        self.assertEqual([len(r['lists']['formFields']) for r in route], [5])

    def test_a_tree_that_the_document_loading_made_is_the_page_even_when_the_test_pressed_its_first_key_in_the_same_read(self):
        """A quick test's Tab is merged with the load's own reasons in the one read (`loadComplete`, `keydown`): that tree is the page loaded, and the state is swept from it and not from the one before it."""
        (load,) = self.read(form(1, 2, ('installed',)), form(2, 3, ('keydown', 'loadComplete', 'observe')), form(3, 1, ('focusin', 'keyup')))
        self.assertEqual((len(load['lists']['formFields']), load['tree']['seq']), (3, 2))


if __name__ == '__main__': unittest.main()
