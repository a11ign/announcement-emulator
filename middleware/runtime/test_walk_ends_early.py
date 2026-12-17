"""A11-623: a Tab walk's predicted stops are the focus moves of the test, and no move the page told of goes unaccounted for. Each `focusin` is a focus stop (`speech`, cause `focus`) or a `lost` record that says what took it:
`silent` (NVDA said nothing when the focus moved there), `same-node` (the element already had the focus), or one of the causes `test_lost_events.py` holds. Before, the first two went without a trace, and a predicted walk that was
shorter than the test's said nothing of why.

The corpus walk of nsw.gov.au stopped at 63 to 120 stops of the 150 Tabs it pressed. The funnel (middleware/results/round-3-causes/a11-623-walk-ends-early.md) shows why: the page's carousel did nothing with the Tabs that came
soon after one another, no `focusin` was made for them, and there was nothing for the runtime to tell. What the runtime was told, it told: so that this stays readable, each move it is told has an outcome here.

No NVDA: the predictor runs on the stand-ins of `test_node_loss.py`; what it would have said is told by `Moving.say`, and a stand-in that says nothing for some elements."""
import os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import predict
from test_focus_trees import Moving
from test_lost_events import focused


NAMES = ['One', 'Two', 'Three', 'Four']


class Walking(Moving):
    QUIET = ()      # the names of the elements NVDA says nothing for

    def say(self, cause, t, page, node, action, report=False, tree_at=None):
        if cause == 'focus' and node['name'] in self.QUIET: return None
        return super().say(cause, t, page, node, action, report=report, tree_at=tree_at)

    def tabs(self, *names):
        """The focus events of Tab presses, 5 ms apart, to buttons that the one late tree holds (DOM node = its number in the list)."""
        self.see(1, *[(name, 10 + i) for i, name in enumerate(NAMES)])
        for n, name in enumerate(names): self.hear(focused(5 * (n + 1), name, 10 + NAMES.index(name)))
        self.see(100, *[(name, 10 + i) for i, name in enumerate(NAMES)])

    def outcomes(self):
        """(the stops told, the `lost` records as (time, cause)) once the run has ended."""
        self.predictor.finish()
        return [m[1] for m in self.moves], [(r['t'], r['cause']) for r in self.lost()]


class ATabWalkAnsweredFromOneLateTree(Walking):
    def test_each_move_of_four_presses_is_a_stop(self):
        self.tabs('One', 'Two', 'Three', 'Four')
        self.assertEqual(self.outcomes(), (['One', 'Two', 'Three', 'Four'], []))


class AMoveThatIsNoStop(Walking):
    QUIET = ('Two',)      # NVDA says nothing for it: the `silent` ones, where a test of `same-node` presses the others

    def test_one_that_nvda_says_nothing_for_is_lost_as_silent(self):
        self.tabs('One', 'Two', 'Three')
        self.assertEqual(self.outcomes(), (['One', 'Three'], [(10, 'silent')]))

    def test_it_is_counted_with_the_events_that_were_lost(self):
        self.tabs('One', 'Two', 'Three')
        stats = self.predictor.finish()
        self.assertEqual((stats['focusEvents'], stats['lostEvents']), (3, 1))

    def test_one_to_the_element_that_already_has_the_focus_is_lost_as_same_node(self):
        self.tabs('One', 'One', 'Three')
        self.assertEqual(self.outcomes(), (['One', 'Three'], [(10, 'same-node')]))

    def test_the_focus_comes_back_to_an_element_it_left_and_that_is_a_stop(self):
        self.tabs('One', 'Three', 'One')
        self.assertEqual(self.outcomes(), (['One', 'Three', 'One'], []))

    def test_each_move_is_a_stop_or_a_lost_record_and_none_is_neither(self):
        presses = ['One', 'One', 'Two', 'Three', 'Four', 'Four', 'Two']
        self.tabs(*presses)
        stops, lost = self.outcomes()
        self.assertEqual(len(stops) + len(lost), len(presses))
        self.assertEqual(lost, [(10, 'same-node'), (15, 'silent'), (30, 'same-node'), (35, 'silent')])


class AFocusTheTreeToldFirst(Walking):
    QUIET = ('Two',)

    def test_the_pages_own_report_of_it_is_the_same_stop_and_not_a_second_one(self):
        """A page whose `focusin` is not yet heard is told from the tree's own focus (`sampled_focus`); the `focusin` that follows is for the element that was told, and is not `lost`."""
        self.see(1, ('One', 10))
        self.see(5, ('One', 10), focusIx=10)      # the tree's own focus is the button
        self.hear(focused(6, 'One', 10))
        self.see(100, ('One', 10))
        self.assertEqual(self.outcomes(), (['One'], []))

    def test_one_that_nvda_said_nothing_for_is_lost_as_silent_when_the_pages_own_report_comes(self):
        self.see(1, ('Two', 11))
        self.see(5, ('Two', 11), focusIx=11)      # the tree's own focus is a button NVDA says nothing for: no stop is told
        self.hear(focused(6, 'Two', 11))
        self.see(100, ('Two', 11))
        self.assertEqual(self.outcomes(), ([], [(6, 'silent')]))

    def test_a_second_report_of_it_is_lost_as_same_node(self):
        self.see(1, ('One', 10))
        self.see(5, ('One', 10), focusIx=10)      # the tree's own focus is the button
        self.hear(focused(6, 'One', 10), focused(8, 'One', 10))
        self.see(100, ('One', 10))
        self.assertEqual(self.outcomes(), (['One'], [(8, 'same-node')]))


class ARecordOfAMoveThatIsNoStopHasWhatTheTestReadsBy(Walking):
    def test_it_names_the_event_and_the_address_as_every_lost_record_does(self):
        self.tabs('One', 'One')
        self.predictor.finish()
        self.assertEqual(self.lost(), [{'kind': 'lost', 't': 10, 'url': 'http://x/', 'event': 'focusin', 'cause': 'same-node', 'resolution': 'none', 'element': {'tag': 'button', 'id': None, 'name': 'One'}}])


if __name__ == '__main__': unittest.main()
