"""A11-609: form fields and links that the fleet's NVDA lists and the prediction does not (round two, groups 3 and 4 of `results/agreement-round-2/README.md`).

Which side is wrong was settled page by page in `results/round-2-causes/a11-609-form-fields-and-links.md`. Most of the units are the page as the fleet's probe and NVDA's own scrolling left it, and are the measure's to
say (page state, A11-583's rule). One cause is the prediction's: a page that draws something more than STATE_QUIET after its last change is swept before it has it. The runtime took a state's sweep when the page
had been quiet for 1.5 s and never looked at the page again, so a feedback form that arrives 2.7 s after the load (canada.ca) was in no sweep, and its buttons were four misses. The fleet's NVDA reads the page
some time after the load, with the form on it.

`fixtures/form-fields-links/late-widget.jsonl.gz` is a Chromium 160.0.8195.19 (Playwright 1.66.0's) reading of `late-widget.html`, a made-up page that draws its feedback form 2.6 s after it has loaded. The scheduling is
tested without NVDA, with the stand-ins of test_node_loss.py; the last tests replay the recording through NVDA itself and are skipped without it."""
import os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import replay
from predictor import modals, page_states
from predictor.predictor import Predictor
from test_empty_load_sweep import page, notice, stub, snapshot, root
from test_node_loss import StandInNvda, node
from test_replay import HAVE, replay_file

FIXTURE = os.path.join(HERE, 'fixtures', 'form-fields-links', 'late-widget.jsonl.gz')
FORM_FIELD_ROLES = ('button', 'searchBox', 'textField', 'checkBox', 'comboBoxSelect')


class StandInThatListsFormFields(StandInNvda):
    """The stand-in sweep, with the buttons and fields of the tree listed too."""
    def setUp(self):
        super().setUp()
        stand_in = sys.modules['sweep']
        sweep_of_links = stand_in.structure_sweep

        def structure_sweep(walker, deadline, leaf_walks=False):
            found, marks = sweep_of_links(walker, deadline, leaf_walks)
            found['formFields'] = [n['name'] for n in walker.snap['nodes'] if n['role'] in FORM_FIELD_ROLES]
            return found, marks
        stand_in.structure_sweep = structure_sweep


def loads_of(records): return [r for r in records if r['kind'] == 'sweep' and r['trigger'] == 'load']


class TheRecordedPage(StandInThatListsFormFields):
    def setUp(self):
        super().setUp()
        records, self.stats = replay.replay(FIXTURE, quiet=True)
        self.loads = loads_of(records)

    def test_a_page_that_draws_a_form_after_it_went_quiet_is_swept_again_with_it(self):
        self.assertEqual(len(self.loads), 2)
        first, second = self.loads
        self.assertEqual(first['lists']['formFields'], ['Search forms', 'Search'])
        self.assertEqual(second['lists']['formFields'], ['Search forms', 'Search', 'Yes', 'No'])

    def test_the_second_is_the_same_load_and_says_which_tree_it_is_late_after(self):
        self.assertEqual(len(self.loads), 2)
        first, second = self.loads
        self.assertEqual((first.get('late'), second['late']), (None, {'quietNodes': 29}))
        self.assertEqual((first['t'], first['endedBy']), (second['t'], 'quiet'))
        self.assertEqual((first['tree']['nodes'], second['tree']['nodes']), (29, 39))

    def test_the_page_is_swept_the_two_times_and_no_more(self):
        self.assertEqual(len(self.stats['sweepMs']), 2)


class TheRecordedPageWithoutTheQuiet(StandInThatListsFormFields):
    def test_a_recording_that_is_replayed_at_once_is_swept_when_it_ends_with_the_form_on_it(self):
        """Why the cause was the quiet: what the runtime does when the page is still being read at the time it is swept is not what it does when it has gone quiet."""
        (load,) = loads_of(replay.replay(FIXTURE)[0])
        self.assertEqual((load['lists']['formFields'], load['endedBy']), (['Search forms', 'Search', 'Yes', 'No'], 'finish'))


class TheLateTree(StandInThatListsFormFields):
    def setUp(self):
        super().setUp()
        self.records = []
        self.predictor = Predictor(self.records.append)

    def quiet(self): self.predictor.settle_states(2e12)

    def run_through(self, first, late):
        """`first` is swept when it goes quiet, then each of `late` is read, and the run ends."""
        for snap in first: self.predictor.on_snapshot(snap)
        self.quiet()
        for snap in late: self.predictor.on_snapshot(snap)
        self.predictor.finish()
        return loads_of(self.records)

    def test_a_tree_that_lists_more_after_the_quiet_is_swept_as_the_page_s_load_again(self):
        loads = self.run_through([page(1, links=60)], [page(2, links=61)])
        self.assertEqual([len(r['lists']['links']) for r in loads], [60, 61])
        self.assertEqual([r.get('late') for r in loads], [None, {'quietNodes': 63}])

    def test_the_tree_it_is_swept_from_is_the_last_one_the_page_had_when_it_went_quiet_again(self):
        loads = self.run_through([page(1, links=60)], [page(2, links=61), page(3, links=62)])
        self.assertEqual([len(r['lists']['links']) for r in loads], [60, 62])
        self.assertEqual((loads[1]['tree']['seq'], loads[1]['trees']), (3, 2))

    def test_a_page_that_does_not_change_after_the_quiet_is_swept_once(self):
        loads = self.run_through([page(1)], [page(2), page(3)])
        self.assertEqual(len(loads), 1)
        self.assertNotIn('late', loads[0])

    def test_a_change_of_what_the_page_says_and_not_of_what_a_sweep_lists_is_not_swept_again(self):
        again = page(2); again['nodes'].append(node(len(again['nodes']), 'paragraph', 'Updated 10:31')); again['nodes'][0]['childrenIx'].append(len(again['nodes']) - 1)
        self.assertEqual(len(self.run_through([page(1)], [again])), 1)

    def test_a_page_is_swept_again_a_bounded_number_of_times_however_often_it_changes(self):
        loads = self.run_through([page(1, links=60)], [page(2, links=61)])
        for n in range(3, 8): self.quiet(); self.predictor.on_snapshot(page(n, links=58 + n))
        self.predictor.finish()
        self.assertEqual(len(loads_of(self.records)), 1 + page_states.LATE_SWEEPS + page_states.LATE_GROWTH_SWEEPS)      # A11-713: a page that grows is swept again, a bounded number of times

    def test_a_dialog_that_hides_the_page_is_not_a_change_of_it(self):
        """Chromium leaves everything outside a modal dialog out of its tree (A11-606): a consent notice that opens late is not the page."""
        loads = self.run_through([page(1)], [notice(2 + modals.NOTICE_BEFORE_THE_READ_MS)])      # after the fleet's NVDA reads (A11-686)
        self.assertEqual(len(loads), 1)
        self.assertEqual(len(loads[0]['lists']['links']), 60)

    def test_a_dialog_that_opens_within_the_fleet_s_read_after_the_load_went_quiet_is_the_load_again(self):
        """The page went quiet at 1 ms and its notice opened 2 ms in, long before the fleet's NVDA reads (A11-686): the load, swept again, is the notice."""
        loads = self.run_through([page(1)], [notice(2)])
        self.assertEqual([r.get('late') is not None for r in loads], [False, True])
        self.assertEqual(loads[1]['lists']['links'], ['More about cookies'])
        self.assertEqual(loads[1]['noticeAfterMs'], 1)      # 2 ms tree, state of 1 ms

    def test_a_dialog_exactly_at_the_window_after_the_quiet_is_the_load_again(self):
        self.assertEqual(len(self.run_through([page(1)], [notice(1 + modals.NOTICE_BEFORE_THE_READ_MS)])), 2)      # the state began at 1 ms

    def test_a_dialog_one_ms_past_the_window_after_the_quiet_is_not(self):
        self.assertEqual(len(self.run_through([page(1)], [notice(2 + modals.NOTICE_BEFORE_THE_READ_MS)])), 1)

    def test_a_late_tree_of_an_earlier_document_is_not_a_change_of_the_next_one(self):
        other = snapshot([node(0, 'rootWebArea', 'Other', childrenIx=[1], docLoaded=True, docUrl='http://x/b', uid=99), node(1, 'link', 'Next')], 3, 'http://x/b')
        loads = self.run_through([page(1)], [other])
        self.assertEqual([(r['url'], r.get('late')) for r in loads], [('http://x/', None), ('http://x/b', None)])

    def test_a_dialog_that_is_larger_than_a_thin_page_is_still_a_dialog_and_not_the_page(self):
        loads = self.run_through([stub(1)], [notice(2 + modals.NOTICE_BEFORE_THE_READ_MS)])
        self.assertEqual(len(loads), 1)

    def test_a_change_after_the_test_pressed_a_key_is_the_test_s_and_not_the_page_s(self):
        for snap in [page(1, links=60)]: self.predictor.on_snapshot(snap)
        self.quiet()
        self.predictor.on_page_event({'e': 'keydown', 'key': 'Tab', 't': 5, 'pageUrl': 'http://x/', 'url': 'http://x/', 'page': 1})
        self.predictor.on_snapshot(page(2, links=61)); self.predictor.finish()
        self.assertEqual(len(loads_of(self.records)), 1)

    def test_a_change_of_a_route_after_the_load_is_not_the_load_s(self):
        self.predictor.on_snapshot(page(1, links=60)); self.quiet()
        self.predictor.on_snapshot(snapshot([root([1], 'http://x/b'), node(1, 'link', 'Elsewhere')], 3, 'http://x/b')); self.quiet()
        self.predictor.on_snapshot(snapshot([root([1, 2], 'http://x/b'), node(1, 'link', 'Elsewhere'), node(2, 'link', 'More')], 4, 'http://x/b')); self.predictor.finish()
        self.assertEqual([(r['trigger'], r.get('late')) for r in self.records if r['kind'] == 'sweep'], [('load', None), ('route', None)])

    def test_a_change_that_goes_away_again_does_not_use_up_the_page_s_one_late_sweep(self):
        self.predictor.on_snapshot(page(1, links=60)); self.quiet()
        self.predictor.on_snapshot(page(2, links=61)); self.predictor.on_snapshot(page(3, links=60)); self.quiet()      # a toast that came and went
        self.predictor.on_snapshot(page(4, links=62)); self.predictor.finish()
        self.assertEqual([len(r['lists']['links']) for r in loads_of(self.records)], [60, 62])

    def test_a_run_without_sweeps_sweeps_nothing_again(self):
        self.predictor = Predictor(self.records.append, sweeps=False)
        self.assertEqual(self.run_through([page(1)], [page(2, links=61)]), [])


SEARCH = ['banner landmark, Site search, search landmark, Search, button', 'Search forms, edit, Search forms', 'Search, button']      # what NVDA lists of the page before the form: the button is listed twice, once with its containers (the two directions of the sweep meet there, as they do on the fleet's canada.ca)
FORM = ['main landmark, Was this page useful?, grouping, Yes, button', 'No, button']
LAST = ['Yes, button']      # A11-738: a form field sweep goes back from the end of the page first (Control+End leaves the caret on the last button), and says the button before it without the group it has just left


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class TheRecordedPageThroughNvda(unittest.TestCase):
    def test_the_first_sweep_is_of_the_page_before_the_form(self):
        first = loads_of(replay_file(FIXTURE, '--quiet')['records'])[0]
        self.assertEqual(first['lists']['formFields'], SEARCH)

    def test_the_second_sweep_lists_the_buttons_of_the_form_that_came_late(self):
        loads = loads_of(replay_file(FIXTURE, '--quiet')['records'])
        self.assertEqual(len(loads), 2)
        second = loads[1]
        self.assertEqual(second['lists']['formFields'], LAST + SEARCH + FORM)
        self.assertEqual(second['late'], {'quietNodes': 29})

    def test_a_page_that_is_read_at_once_has_the_form_in_its_one_sweep(self):
        (load,) = loads_of(replay_file(FIXTURE)['records'])
        self.assertEqual(load['lists']['formFields'], LAST + SEARCH + FORM)


if __name__ == '__main__': unittest.main()
