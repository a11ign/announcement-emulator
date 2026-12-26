"""A11-954: a page's script can set `expanded` or `collapsed` at the test's first Tab (18540: `aria-expanded="false"` on a button). The fleet's NVDA reads its lists before it presses Tab, so the `load` that is swept from that key's own
read (A11-740) says of the nodes read before the key what they said then.

The stand-ins of test_acted_state.py list names without states, so these look at the tree handed to the sweep."""
import os, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from predictor.predictor import Predictor
from test_empty_load_sweep import snapshot, root
from test_form_fields_links import StandInThatListsFormFields
from test_node_loss import node

KEY = ('keydown', 'keyup', 'mutation')
COLLAPSED, EXPANDED = {'collapsed': True}, {'expanded': True}


def page(t, *states, why=('mutation',), backend=None):
    """A page of buttons, one for each dict of states given; `backend` numbers their DOM nodes from there."""
    buttons = [node(ix, 'button', f'Button {ix}', state=dict(state), **({} if backend is None else {'backendId': backend + ix})) for ix, state in enumerate(states, 1)]
    return snapshot([root(list(range(1, len(states) + 1))), *buttons], t, why=list(why))


def states_of(tree): return [n['state'] for n in tree['nodes'][1:]]


class TheStateTheFirstKeySet(StandInThatListsFormFields):
    def setUp(self):
        super().setUp()
        self.swept = []
        stand_in = sys.modules['sweep']
        listed = stand_in.structure_sweep

        def structure_sweep(walker, deadline, leaf_walks=False):
            self.swept.append(walker.snap)
            return listed(walker, deadline, leaf_walks)
        stand_in.structure_sweep = structure_sweep
        self.predictor = Predictor(lambda record: None)

    def states_swept(self, *snaps):
        """The states of each button of the one tree the `load` is swept from."""
        for snap in snaps: self.predictor.on_snapshot(snap)
        self.predictor.finish()
        (tree,) = self.swept
        return states_of(tree)

    def test_a_state_the_first_key_added_is_not_swept(self):
        self.assertEqual(self.states_swept(page(1, {}), page(2, COLLAPSED, why=KEY)), [{}])

    def test_the_same_page_quiet_before_the_key_is_swept_alike(self):
        self.predictor.on_snapshot(page(1, {}))
        self.predictor.settle_states(2e12)
        self.assertEqual(self.states_swept(page(2, COLLAPSED, why=KEY)), [{}])

    def test_a_state_the_first_key_turned_over_or_removed_is_swept_as_it_was(self):
        self.assertEqual(self.states_swept(page(1, COLLAPSED, COLLAPSED, EXPANDED), page(2, EXPANDED, {}, COLLAPSED, why=KEY)), [COLLAPSED, COLLAPSED, EXPANDED])

    def test_only_expanded_and_collapsed_are_taken_from_before_the_key(self):
        after = {'collapsed': True, 'focused': True, 'checked': True}
        self.assertEqual(self.states_swept(page(1, {}), page(2, after, why=KEY)), [{'focused': True, 'checked': True}])

    def test_a_late_draw_in_the_keys_read_is_swept_with_its_own_states(self):
        self.assertEqual(self.states_swept(page(1, {}), page(2, COLLAPSED, EXPANDED, why=KEY)), [{}, EXPANDED])      # A11-740, 18173

    def test_a_uid_that_passed_to_another_element_keeps_that_elements_state(self):
        self.assertEqual(self.states_swept(page(1, {}, backend=10), page(2, COLLAPSED, why=KEY, backend=20)), [COLLAPSED])      # a frame's nodes are numbered anew at each read

    def test_a_state_whose_first_tree_is_a_keys_read_is_swept_as_read(self):
        self.assertEqual(self.states_swept(page(1, COLLAPSED, why=KEY)), [COLLAPSED])

    def test_a_state_a_second_key_set_is_swept_where_the_first_came_with_the_load(self):
        self.assertEqual(self.states_swept(page(1, COLLAPSED, why=('loadComplete', 'keydown')), page(2, EXPANDED, why=KEY)), [EXPANDED])

    def test_a_late_load_opened_after_the_first_key_is_swept_with_what_a_later_key_set(self):
        self.predictor.on_snapshot(page(1, COLLAPSED))
        self.predictor.on_snapshot(page(2, COLLAPSED, why=KEY))
        self.predictor.settle_states(2e12)
        for snap in (page(3, COLLAPSED, {}), page(4, COLLAPSED), page(5, EXPANDED, {}, why=KEY)): self.predictor.on_snapshot(snap)      # a late draw, drawn away again, and then a key
        self.predictor.finish()
        self.assertEqual(states_of(self.swept[-1]), [EXPANDED, {}])

    def test_a_tab_stop_is_still_answered_from_the_tree_as_read(self):
        before, after = page(1, {}), page(2, COLLAPSED, why=KEY)
        self.predictor.on_snapshot(before)
        self.predictor.on_snapshot(after)
        kept = self.predictor.pages[1]
        self.assertEqual([tree['nodes'][1]['state'] for tree in (kept.trees[-1], kept.last, after)], [COLLAPSED] * 3)


if __name__ == '__main__': unittest.main()
