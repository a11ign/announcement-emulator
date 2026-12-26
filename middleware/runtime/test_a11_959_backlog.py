"""A11-959, step 2: a predictor that is behind decides by when things happened, and a focus move the browser never explained is said to be one.

On a busy host Foresay was up to 248 s behind what the browser's side told. No load went quiet, as quiet was judged by the clock when a tree was handled; a move the browser did not answer in time was matched by the
element's name, and a namesake answered; and a move was told from a tree read after the focus had left, although the tree being read as it was made showed it. The evidence: results/dev-loop/a11-959/cause.md.

Made-up pages, with the stand-ins of test_node_loss.py, so that no NVDA is needed."""
import os, sys, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import main
from predictor import page_states
from predictor.predictor import Predictor
from test_empty_load_sweep import page
from test_node_loss import StandInNvda, node

URL = 'http://x/'
LOAD, LATER, KEY = 100.0, 110.0, 130.0      # when the first tree, a later one and the test's first key came to the runtime, in seconds


def read(arrived, seq, links, took=0.1):
    """A tree of the page that came at `arrived` after a read of `took` seconds."""
    return dict(page(round((arrived - took) * 1000), links=links), seq=seq, ms=took * 1000)


def tab(t): return {'e': 'keydown', 't': round(t * 1000), 'key': 'Tab', 'page': 1, 'url': URL, 'pageUrl': URL}


class Fed(StandInNvda):
    def setUp(self):
        super().setUp()
        self.handled_at = LOAD
        self.new_run()

    def new_run(self):
        self.records = []
        self.predictor = Predictor(self.records.append)
        self.feed = main.Feed(self.predictor, lambda message: self.records.append(message['rec']), lambda: self.handled_at)

    def come(self, kind, body, arrived, behind=0):
        self.handled_at = arrived + behind
        self.feed.arrive(kind, body, arrived)

    def idle(self, at):
        self.handled_at = at
        for _ in range(3): self.feed.tick(lambda: False)

    def loads(self):
        """What the load sweeps say, in one order whenever they were made."""
        sweeps = [r for r in self.records if r['kind'] == 'sweep' and r['trigger'] == 'load']
        return sorted(({k: v for k, v in r.items() if k not in ('ms', 'sweepMs')} for r in sweeps), key=lambda r: r['treeAt'])

    def ended(self): return [(len(r['lists']['links']), r['endedBy']) for r in self.loads()]

    def state(self): return self.predictor.pages[1].state


class QuietIsJudgedByWhenThingsCame(Fed):
    SEQUENCE = (('snap', read(LOAD, 1, links=5), LOAD), ('snap', read(LATER, 2, links=60), LATER), ('page', tab(KEY), KEY))

    def test_a_run_handled_100_s_late_gives_the_records_of_one_handled_on_time(self):
        for kind, body, arrived in self.SEQUENCE:
            self.come(kind, dict(body), arrived)
            self.idle(arrived + 3)
        self.feed.drained()
        on_time = self.loads()
        self.new_run()
        for kind, body, arrived in self.SEQUENCE: self.come(kind, dict(body), arrived, behind=100)
        self.feed.drained()
        self.assertEqual([(len(r['lists']['links']), r['endedBy'], 'late' in r) for r in on_time], [(5, 'quiet', False), (60, 'quiet', True)])
        self.assertEqual(self.loads(), on_time)

    def test_a_tree_whose_read_began_within_the_quiet_is_of_the_same_state(self):
        self.come('snap', read(LOAD, 1, links=5), LOAD, behind=100)
        self.come('snap', read(LOAD + 3, 2, links=60, took=2), LOAD + 3, behind=100)      # read from 1 s after the last tree came
        self.feed.drained()
        self.assertEqual(self.ended(), [(60, 'finish')])

    def test_a_read_in_flight_holds_the_state_for_the_bound_and_no_longer(self):
        within, beyond = LOAD + page_states.STATE_QUIET + page_states.BUSY_HOLD - 0.5, LOAD + page_states.STATE_QUIET + page_states.BUSY_HOLD + 0.5
        for arrived, expected in ((within, [(60, 'finish')]), (beyond, [(5, 'quiet'), (60, 'finish')])):
            self.new_run()
            self.come('snap', read(LOAD, 1, links=5), LOAD)
            self.come('snap', read(arrived, 2, links=60, took=arrived - LOAD - 1), arrived)
            self.feed.drained()
            self.assertEqual(self.ended(), expected)

    def test_a_read_an_idle_moment_saw_holds_the_state_though_it_began_after_the_quiet(self):
        for late in (('page', tab(LOAD + 2), LOAD + 2), ('snap', read(LOAD + 3, 2, links=60), LOAD + 3)):
            self.new_run()
            self.come('snap', read(LOAD, 1, links=5), LOAD)
            self.handled_at = LOAD + page_states.STATE_QUIET + 0.1
            self.feed.tick(lambda: True)
            self.come(*late)
            self.assertIsNotNone(self.state())
            self.assertEqual(self.loads(), [])

    def test_the_page_s_clock_says_nothing_of_the_quiet(self):
        self.come('snap', read(LOAD, 1, links=5), LOAD)
        self.come('snap', dict(read(LOAD + 1, 2, links=60), t=9_000_000_000), LOAD + 1)
        self.feed.drained()
        self.assertEqual(self.ended(), [(60, 'finish')])

    def test_a_key_that_came_after_the_quiet_finds_the_state_over_however_late_it_is_handled(self):
        self.come('snap', read(LOAD, 1, links=5), LOAD)
        self.come('page', tab(KEY), KEY, behind=100)
        self.assertIsNone(self.state())

    def test_a_key_is_not_dated_past_a_tree_that_is_still_held_for_the_one_before_it(self):
        self.come('snap', read(LOAD, 1, links=5), LOAD)
        self.come('snap', read(LOAD + 1, 3, links=60), LOAD + 1)      # the second has not come
        self.come('page', tab(KEY), LOAD + 1.2 + page_states.STATE_QUIET)
        self.assertIsNotNone(self.state())

    def test_an_event_taken_from_the_browser_s_side_at_the_end_says_nothing_of_the_quiet(self):
        self.come('snap', read(LOAD, 1, links=5), LOAD)
        self.come('page', dict(tab(KEY), undelivered=True), KEY)
        self.assertIsNotNone(self.state())


def element(ix, role, name, **extra): return node(ix, role, name, htmlTag='a', backendId=ix + 10, **extra)


def window(t, focus=0, took=100, dom=True):
    """A tree with three links, two of them called `Law`; `focus` is the link that has the focus. `dom=False`: a tree that holds no DOM node."""
    nodes = [node(0, 'rootWebArea', 'Courses', childrenIx=[1, 2, 3], docLoaded=True, docUrl=URL, backendId=10), element(1, 'link', 'Law'), element(2, 'link', 'Law'), element(3, 'link', 'Save')]
    if not dom: nodes = [{k: v for k, v in n.items() if k != 'backendId'} for n in nodes]
    return {'nodes': nodes, 'focusIx': focus, 'sel': {}, 'url': URL, 't': t, 'ms': took, 'page': 1, 'seq': t, 'why': ['mutation']}


def move(t, element=None, **extra):
    """The page's `focusin`: of the link `element` as the browser named it, or with no answer of the browser's."""
    named = {} if element is None else {'backendNodeId': element + 10, 'resolution': 'node'}
    return {'e': 'focusin', 't': t, 'tag': 'a', 'names': ['Law'], 'page': 1, 'url': URL, 'pageUrl': URL, **named, **extra}


class Moving(StandInNvda):
    def setUp(self):
        super().setUp()
        self.records, self.told = [], []
        self.predictor = Predictor(self.records.append)
        patch = mock.patch.object(self.predictor, 'tell_move_or_lose_it', side_effect=self.tell); patch.start(); self.addCleanup(patch.stop)

    def tell(self, page, snap, node, event):
        self.told.append((snap['t'], node['uid']))
        page.focus_uid = node['uid']

    def see(self, *things):
        for thing in things:
            if 'e' in thing: self.predictor.on_page_event(thing)
            else: self.predictor.on_snapshot(thing)

    def lost(self):
        self.predictor.finish()
        return [(r['t'], r['cause']) for r in self.records if r['kind'] == 'lost']


class AMoveTheBrowserNeverExplained(Moving):
    def test_no_namesake_is_told_and_the_move_is_lost_as_unanswered(self):
        for how in ('timeout', 'no-element'):
            with self.subTest(how):
                self.setUp()
                self.see(window(1000), move(1010, resolution=how), window(1100))
                self.assertEqual((self.lost(), self.told), ([(1010, 'unanswered')], []))
                self.assertEqual(self.predictor.stats['unresolvedFocus'], 1)

    def test_a_question_that_failed_or_was_closed_and_a_tree_with_no_dom_node_are_matched_by_name_as_before(self):
        for how, dom in (('failed', True), ('closed', True), ('timeout', False)):
            with self.subTest(how):
                self.setUp()
                self.see(window(1000, dom=dom), move(1010, resolution=how), window(1100, dom=dom))
                self.assertEqual((self.told, self.lost()), ([(1100, 1)], []))

    def test_the_element_the_focus_was_on_before_is_a_new_stop_after_it(self):
        self.see(window(1000), move(1010, element=1), window(1100), move(1110, resolution='timeout'), window(1200), move(1210, element=1), window(1300))
        self.assertEqual((self.told, self.lost()), ([(1100, 1), (1300, 1)], [(1110, 'unanswered')]))

    def test_the_tree_s_own_focus_is_not_told_for_it(self):
        self.see(window(1000), move(1010, resolution='timeout'), window(1100, focus=2))
        self.assertEqual((self.lost(), [r for r in self.records if r['kind'] == 'speech' and r['cause'] == 'focus']), ([(1010, 'unanswered')], []))
        self.assertIsNone(self.predictor.pages[1].focus_uid)


class AfterAMoveTheBrowserNeverExplained(Moving):
    def typing(self, t, editable=True): return {'e': 'keydown', 't': t, 'key': 'a', 'page': 1, 'url': URL, 'pageUrl': URL, 'at': {'editable': editable}}

    def test_a_key_typed_into_a_field_is_lost_with_it_and_one_elsewhere_is_no_event_to_tell(self):
        self.see(window(1000), move(1010, resolution='timeout'), window(1100), self.typing(1110), self.typing(1120, editable=False), window(1200))
        self.assertEqual(sorted(self.lost()), [(1010, 'unanswered'), (1110, 'unanswered')])

    def test_no_tab_is_taken_from_where_nvda_was_left_until_a_move_is_told_again(self):
        self.see(window(1000), move(1010, resolution='timeout'), window(1100))
        page = self.predictor.pages[1]
        self.assertTrue(page.focus_unknown)
        with mock.patch.object(self.predictor, 'document_for') as used: self.predictor.tab_from_the_caret(page, tab(1.15))
        used.assert_not_called()


class AMoveShownByTheTreeBeingRead(Moving):
    """The focus goes to `Save` (link 3) while a tree is read, and then on to link 1. The browser's answer comes after that tree was handled."""
    SAVE, ON = 3, 1

    def saved(self, over_focus=3, next_read_at=1500, on=True):
        self.see(window(900), window(1000, focus=over_focus), move(1010, element=self.SAVE), *([move(1400, element=self.ON)] if on else []), window(next_read_at, focus=self.ON if on else self.SAVE))
        return self.told[0]

    def test_it_is_told_from_that_tree_where_the_next_was_read_after_the_focus_had_left(self):
        self.assertEqual(self.saved(), (1000, self.SAVE))
        self.assertEqual(self.predictor.stats['earlierTreeFocus'], 1)

    def test_a_tree_read_in_the_millisecond_of_the_next_move_was_read_after_it(self):
        self.assertEqual(self.saved(next_read_at=1400), (1000, self.SAVE))

    def test_it_waits_for_a_next_move_that_is_heard_after_the_tree_it_caused(self):
        self.see(window(900), window(1000, focus=self.SAVE), move(1010, element=self.SAVE), window(1400, focus=self.ON))
        self.assertEqual(self.told, [])
        self.see(move(1400, element=self.ON), window(1500, focus=self.ON))
        self.assertEqual(self.told, [(1000, self.SAVE), (1500, self.ON)])

    def test_it_does_not_wait_for_ever_for_a_move_that_is_not_heard(self):
        self.see(window(900), window(1000, focus=self.SAVE), move(1010, element=self.SAVE), window(1400, focus=self.ON), window(1500, focus=self.ON))
        self.assertEqual(self.told, [(1500, self.SAVE)])

    def test_a_move_that_nvda_s_own_tab_replaces_is_told_from_the_newest_tree(self):
        self.see(window(900), window(1000, focus=self.SAVE), move(1010, element=self.SAVE), move(1400, element=self.ON))
        self.predictor.pages[1].tab_target = {'uid': 2, 't': 1005}
        self.see(window(1500, focus=self.ON))
        self.assertEqual(self.told[0], (1500, self.SAVE))

    def test_what_came_after_a_move_that_waits_is_answered_after_it(self):
        answered = []
        with mock.patch.object(self.predictor, 'on_key', side_effect=lambda page, event: answered.append('key')):
            self.see(window(900), window(1000, focus=self.SAVE), move(1010, element=self.SAVE), dict(tab(1.2), t=1200), window(1400, focus=self.ON))
            self.assertEqual((self.told, answered), ([], []))
            self.see(move(1210, element=self.ON), window(1500, focus=self.ON))
        self.assertEqual((self.told[0], answered), ((1000, self.SAVE), ['key']))

    def test_the_next_tree_tells_it_where_that_was_read_before_the_focus_left(self):
        self.assertEqual(self.saved(next_read_at=1300), (1300, self.SAVE))

    def test_the_next_tree_tells_it_where_the_focus_did_not_move_again(self):
        self.assertEqual(self.saved(on=False), (1500, self.SAVE))

    def test_the_next_tree_tells_it_where_the_one_being_read_has_the_focus_elsewhere(self):
        self.assertEqual(self.saved(over_focus=2), (1500, self.SAVE))


if __name__ == '__main__': unittest.main()
