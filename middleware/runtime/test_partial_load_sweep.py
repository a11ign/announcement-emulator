"""A11-713: a page drawn in more bursts than one late sweep covers is swept from a tree that lacks its last widget.

walmart.com's passive read in `results/round-3-causes/a11-713-walmart-partial-trees.md`: its offers turn over (a carousel), its assistant button comes last, and each burst is more than STATE_QUIET after the one before.
The load went quiet and was swept, a turn of the carousel took the one late sweep (A11-609), and the button, drawn 4 s later, was in no sweep: a form-field unit that the fleet's NVDA lists, missed. A page that is
swept again is now swept again once more for each tree that lists something no sweep of its load listed, up to LATE_SWEEPS + LATE_GROWTH_SWEEPS in all; a tree that lists only what was listed (a carousel turned back)
is not a reason to sweep, and neither is a page that is drawn in one burst.

`fixtures/partial-load/partial-load.jsonl.gz` is a Chromium 160.0.8195.19 reading of `partial-load.html`, a made-up page of three such bursts. The scheduling is tested without NVDA, with the stand-ins of test_node_loss.py."""
import os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from predictor import modals, page_states
from predictor.predictor import Predictor
from test_empty_load_sweep import page, snapshot, root, notice
from test_form_fields_links import StandInThatListsFormFields, loads_of
from test_node_loss import node
from test_replay import HAVE, replay_file

FIXTURE = os.path.join(HERE, 'fixtures', 'partial-load', 'partial-load.jsonl.gz')


def shop(t, slide='Spring bulbs', button=None):
    """A page of three department links, one offer (`slide`) and, once it is drawn, an assistant `button`."""
    shown = [('link', 'Tools'), ('link', 'Seeds'), ('link', 'Pots'), ('link', slide), *([('button', button)] if button else [])]
    return snapshot([root(list(range(1, len(shown) + 1))), *[node(ix, role, name) for ix, (role, name) in enumerate(shown, 1)]], t)


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class TheRecordedPageThroughNvda(unittest.TestCase):
    @classmethod
    def setUpClass(cls): cls.loads = loads_of(replay_file(FIXTURE)['records'])

    def test_the_button_drawn_after_the_offers_turned_over_is_in_the_page_s_last_load_sweep(self):
        self.assertEqual([r['tree']['nodes'] for r in self.loads], [25, 25, 28])      # the last sweep is of the tree that has the button
        self.assertEqual(self.loads[-1]['lists']['formFields'], [])      # which is the page's one form field and its last element: where Control+End leaves the caret, the fleet's walks (A11-738) do not reach it

    def test_the_page_is_swept_from_its_first_quiet_and_again_for_each_burst_that_listed_something_new(self):
        """The offers turned over (1), came back (not new), and the button came (2): three sweeps of one load, the last two `late`."""
        self.assertEqual([(any('Spring bulbs' in u for u in r['lists']['links']), any('Winter coats' in u for u in r['lists']['links']), bool(r['lists']['formFields']), r.get('late') is not None) for r in self.loads],
                         [(True, False, False, False), (False, True, False, True), (True, False, False, True)])


class TheLateGrowth(StandInThatListsFormFields):
    def setUp(self):
        super().setUp()
        self.records = []
        self.predictor = Predictor(self.records.append)

    def quiet(self): self.predictor.settle_states(2e12)

    def read(self, *snaps):
        """Each tree is read after the page has gone quiet since the one before it."""
        for n, snap in enumerate(snaps):
            if n: self.quiet()
            self.predictor.on_snapshot(snap)
        self.predictor.finish()
        return loads_of(self.records)

    def test_a_widget_drawn_after_a_turn_of_the_offers_is_swept(self):
        loads = self.read(shop(1), shop(2, 'Winter coats'), shop(3, 'Winter coats', 'Ask'))
        self.assertEqual([r['lists']['formFields'] for r in loads], [[], [], ['Ask']])

    def test_a_widget_drawn_after_the_offers_turned_over_and_back_is_swept(self):
        loads = self.read(shop(1), shop(2, 'Winter coats'), shop(3), shop(4, button='Ask'))
        self.assertEqual([r['lists']['formFields'] for r in loads], [[], [], ['Ask']])
        self.assertEqual(len(loads), 3)      # the offers coming back are no sweep

    def test_offers_that_only_turn_over_and_come_back_are_swept_the_once_for_the_turn(self):
        loads = self.read(shop(1), shop(2, 'Winter coats'), shop(3), shop(4, 'Winter coats'), shop(5))
        self.assertEqual(len(loads), 2)

    def test_a_page_drawn_in_one_burst_is_swept_once_and_not_again(self):
        """The cost bound: trees that follow each other within the quiet are one state, and a page that does not change after it has one sweep."""
        for n in range(1, 6): self.predictor.on_snapshot(shop(n, 'Winter coats' if n % 2 else 'Spring bulbs', 'Ask' if n > 3 else None))
        self.predictor.finish()
        (load,) = loads_of(self.records)
        self.assertNotIn('late', load)
        self.assertEqual(load['trees'], 5)

    def test_a_page_that_keeps_growing_is_swept_at_most_the_bounded_number_of_times(self):
        loads = self.read(*[page(n, links=60 + n) for n in range(1, 9)])
        self.assertEqual(len(loads), 1 + page_states.LATE_SWEEPS + page_states.LATE_GROWTH_SWEEPS)
        self.assertEqual(page_states.LATE_SWEEPS + page_states.LATE_GROWTH_SWEEPS, 3)

    def test_a_late_sweep_says_which_tree_it_is_late_after(self):
        loads = self.read(shop(1), shop(2, 'Winter coats'), shop(3, 'Winter coats', 'Ask'))
        self.assertEqual([r.get('late') for r in loads], [None, {'quietNodes': 5}, {'quietNodes': 5}])
        self.assertEqual([r['tree']['nodes'] for r in loads], [5, 5, 6])

    def test_a_key_pressed_while_the_page_is_swept_again_ends_the_late_sweeps(self):
        """The test has begun to act on the page (A11-609): what it draws after that is the test's, and a late sweep that goes quiet after the key does not open the load again."""
        self.predictor.on_snapshot(shop(1)); self.quiet()
        self.predictor.on_snapshot(shop(2, 'Winter coats'))
        self.predictor.on_page_event({'e': 'keydown', 'key': 'Tab', 't': 5, 'pageUrl': 'http://x/', 'url': 'http://x/', 'page': 1})
        self.quiet()
        self.predictor.on_snapshot(shop(3, 'Winter coats', 'Ask')); self.predictor.finish()
        self.assertEqual(len(loads_of(self.records)), 2)

    def test_a_notice_that_opens_after_the_read_is_not_the_page_even_after_a_late_sweep_of_a_notice(self):
        """The guard of A11-606 and A11-686 is about the tree the load was swept from, and a late sweep of a notice within the read does not switch it off for the next."""
        self.read(page(1), notice(2), other_notice(3 + modals.NOTICE_BEFORE_THE_READ_MS))
        self.assertEqual(len(loads_of(self.records)), 2)


def other_notice(t):
    n = notice(t); n['nodes'][1]['name'] = 'Survey'; n['nodes'][3]['name'] = 'Not now'; return n


if __name__ == '__main__': unittest.main()
