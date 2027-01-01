"""A11-1224: two of a page's events can have one millisecond, and what came before a key was then taken as coming after it. The order they were heard in, which is the order the page made them in (cdp.py `_deliver`),
decides such a tie (`predictor/keys.py` `came_after`). Each case is run with its events in one millisecond and again some milliseconds apart.

The stops a walk is marked with, and a Tab that moved nothing, need no NVDA (the stand-ins of `test_a11_909_silent_tab.py`). Where NVDA's Tab goes does: real NVDA, as in `test_a11_797_tab_from_the_caret.py`."""
import types, unittest

from test_a11_909_silent_tab import Telling, tree
from test_a11_797_tab_from_the_caret import focusin, node, page, run, tab
from test_aria_hidden import HAVE
from test_lost_events import focus, key
from predictor.keys import came_after, next_focus_move, note_typed, passed_focus_moves, tabbed_to, turn_ended, typed_after
from predictor.tabs import Tabs

APART, TOGETHER = (1, 2, 3, 4), (10, 10, 10, 10)


def press(t, doc='one', **extra): return key(t, name='Tab', doc=doc, **extra)
def move(t, uid=3, doc='one'): return focus(t, backendNodeId=uid, doc=doc)


class ThePassedStop(Telling):
    def passed(self, *steps):
        """The times of the focus moves marked as no stop."""
        self.run_page(dict(tree(1), doc='one'), *steps, dict(tree(10_000), doc='one'))
        return [r['stopAt'] for r in self.records if r['kind'] == 'focus-passed']

    def test_a_move_heard_before_the_tab_is_no_stop_the_tab_passed_over(self):
        for before, at, stop, _ in (APART, TOGETHER):
            with self.subTest(times=(before, at, stop)):
                self.setUp()
                self.assertEqual(self.passed(move(before), press(at), move(stop, uid=1)), [])

    def test_a_move_heard_after_the_tab_and_passed_on_is_still_no_stop(self):
        for at, first, second, _ in (APART, TOGETHER):
            with self.subTest(times=(at, first, second)):
                self.setUp()
                self.assertEqual(self.passed(press(at), move(first), move(second, uid=1)), [first])

    def test_a_move_heard_after_the_next_key_is_not_of_the_press_before_it(self):
        for at, stop, following, later in (APART, TOGETHER):
            with self.subTest(times=(at, stop, following, later)):
                self.setUp()
                self.assertEqual(self.passed(press(at), move(stop), key(following, name='Escape', doc='one'), move(later, uid=1)), [])

    def test_a_frames_events_keep_to_their_times(self):
        """A frame's clock reading is not the top's: a key of no document in the same millisecond is still before the move."""
        self.assertEqual(self.passed(press(10), move(11), key(11, name='Escape'), move(11, uid=1)), [])


class ATabThatMovedNothing(Telling):
    def test_a_move_heard_before_the_tab_and_answered_after_it_leaves_the_stop(self):
        """The first tree has not the element the move went to, so the move is answered again after the key."""
        for before, at in ((1, 10), (10, 10)):
            with self.subTest(times=(before, at)):
                self.setUp()
                self.run_page(tree(1), focus(before, backendNodeId=99, names=['Gone'], doc='one'), press(at), dict(tree(20), doc=None))
                self.assertEqual([stop[:2] for stop in self.stops()], [(at, 0)])


def numbered(*events):
    """The events as the predictor hears them: each with the number it arrived in."""
    return [dict(event, page=1, nth=n) for n, event in enumerate(events)]


def typing(t): return key(t, name='x', doc='one', at={'editable': True})


class WhatElseOrdersAPagesEvents(unittest.TestCase):
    """The other places that ask which of two of a page's events came first. `APART`: the later is 1 ms on; `TOGETHER`: in one millisecond."""
    TIMES = ((9, 10), (10, 10))

    def test_the_time_decides_where_it_differs_whatever_was_heard_first(self):
        heard_first, heard_last = numbered(press(11), move(10))
        self.assertTrue(came_after(heard_first, heard_last))
        self.assertFalse(came_after(heard_last, heard_first))

    def test_a_frames_event_in_the_same_millisecond_is_taken_for_the_later(self):
        heard_first, framed = numbered(press(10), focus(10, backendNodeId=3))
        self.assertTrue(came_after(heard_first, framed))
        self.assertTrue(came_after(framed, heard_first))

    def test_a_key_heard_after_a_move_of_its_millisecond_leaves_the_move_the_presss(self):
        heard = numbered(press(10), move(10), move(10, uid=1), key(10, name='Escape', doc='one'))
        self.assertEqual(passed_focus_moves(heard, heard[2]), [(heard[1], heard[2])])

    def test_a_move_heard_after_the_next_key_of_its_millisecond_is_not_the_presss(self):
        heard = numbered(press(10), move(10), key(10, name='Escape', doc='one'), move(10, uid=1))
        self.assertEqual(passed_focus_moves(heard, heard[1]), [])

    def test_a_turn_is_ended_by_what_was_heard_after_the_move_and_not_before_it(self):
        for earlier, later in self.TIMES:
            with self.subTest(times=(earlier, later)):
                before, moved_here = numbered(press(earlier), move(later))
                self.assertIsNone(turn_ended([before, moved_here], moved_here))
                moved_here, after = numbered(move(earlier), press(later))
                self.assertEqual(turn_ended([moved_here, after], moved_here), later)

    def test_the_next_focus_move_is_the_one_heard_after(self):
        for earlier, later in self.TIMES:
            with self.subTest(times=(earlier, later)):
                before, moved_here = numbered(move(earlier), move(later, uid=1))
                self.assertIsNone(next_focus_move([before, moved_here], moved_here))
                self.assertIs(next_focus_move([before, moved_here], before), moved_here)

    def test_a_key_typed_after_the_move_is_one_heard_after_it(self):
        for earlier, later in self.TIMES:
            with self.subTest(times=(earlier, later)):
                for first, second, expected in ((typing(earlier), move(later), None), (move(earlier), typing(later), later)):
                    events, typed = numbered(first, second), {}
                    for event in events: note_typed(typed, event)
                    self.assertEqual(typed_after(typed, next(e for e in events if e['e'] == 'focusin')), expected)

    def test_a_move_is_a_tabs_only_where_the_tab_was_heard_before_it(self):
        for earlier, later in self.TIMES:
            with self.subTest(times=(earlier, later)):
                heard = numbered(press(earlier), move(later))
                self.assertTrue(tabbed_to(heard, heard[1]))
                heard = numbered(move(earlier), press(later))
                self.assertFalse(tabbed_to(heard, heard[0]))

    def test_another_move_between_the_tab_and_this_one_takes_the_tab_from_it(self):
        for earlier, later in self.TIMES:
            with self.subTest(times=(earlier, later)):
                heard = numbered(press(earlier), move(earlier), move(later, uid=1))
                self.assertFalse(tabbed_to(heard, heard[2]))
                heard = numbered(press(earlier), move(earlier), move(later, uid=1))
                self.assertTrue(tabbed_to(heard, heard[1]))

    def test_a_key_that_changes_a_number_counts_where_it_was_heard_after_the_move(self):
        for earlier, later in self.TIMES:
            with self.subTest(times=(earlier, later)):
                heard = numbered(press(earlier), move(earlier), key(later, name='ArrowUp', doc='one'))
                self.assertFalse(tabbed_to(heard, heard[1]))

    def test_nvdas_target_is_of_a_move_heard_after_the_tab(self):
        snap = tree(1)
        for earlier, later in self.TIMES:
            with self.subTest(times=(earlier, later)):
                for first, second, expected in ((move(earlier), press(later), None), (press(earlier), move(later), 3)):
                    events = numbered(first, second)
                    tab_key, moved_here = sorted(events, key=lambda e: e['e'] != 'keydown')
                    page_of = types.SimpleNamespace(tab_target={'uid': snap['nodes'][-1]['uid'], 't': tab_key['t'], 'nth': tab_key['nth'], 'doc': 'one'})
                    target = Tabs().tab_target_of(page_of, snap, snap['nodes'][0], moved_here)
                    self.assertEqual(target and snap['nodes'][-1]['backendId'], expected)


def control_home(t): return dict(tab(t, key='Home'), ctrl=True, doc='one')
def pressed(t): return dict(tab(t), doc='one')
def moved(ix, t): return dict(focusin(ix, t), doc='one')


def body():
    return (node(1, 'link', 'Skip to content', focusable=True), node(2, 'link', 'Tides', focusable=True), node(3, 'link', 'Wind', focusable=True), node(4, 'link', 'Rain', focusable=True))


def gone(t):
    """A focus move to an element no tree has, which is answered again with each later tree."""
    return dict(moved(1, t), backendNodeId=999, names=['Gone'])


def nvdas_targets(records): return [r['nvda']['name'] for r in records if r['kind'] == 'tab-differs']


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
class NvdasNextTab(unittest.TestCase):
    """The page's script has put the focus on the third link, and NVDA's caret is there with it; the browser's Tab goes on from there to the fourth."""
    def targets(self, *events):
        records = run(('snap', page(*body())), ('page', moved(3, 150)), ('snap', page(*body(), focus=3, t=160)),
                      *(('page', event) for event in events), ('snap', page(*body(), focus=3, t=300)), ('snap', page(*body(), focus=3, t=400)),
                      ('page', pressed(600)), ('page', moved(4, 601)), ('snap', page(*body(), focus=4, t=700)))
        return nvdas_targets(records)

    def test_goes_from_the_top_after_a_control_home_that_follows_a_move_answered_late(self):
        for before, home in ((190, 200), (200, 200)):
            with self.subTest(times=(before, home)):
                self.assertEqual(self.targets(gone(before), control_home(home)), ['Tides'])

    def test_goes_from_the_focus_after_a_move_that_follows_the_control_home(self):
        for home, after in ((200, 210), (200, 200)):
            with self.subTest(times=(home, after)):
                self.assertEqual(self.targets(control_home(home), moved(3, after)), [])


if __name__ == '__main__': unittest.main()
