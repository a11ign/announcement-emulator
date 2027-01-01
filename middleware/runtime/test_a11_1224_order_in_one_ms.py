"""A11-1224: two of a page's events can have one millisecond, and what came before a key was then taken as coming after it. The order they were heard in, which is the order the page made them in (cdp.py `_deliver`),
decides such a tie (`predictor/keys.py` `came_after`). Each case is run with its events in one millisecond and again some milliseconds apart.

The stops a walk is marked with, and a Tab that moved nothing, need no NVDA (the stand-ins of `test_a11_909_silent_tab.py`). Where NVDA's Tab goes does: real NVDA, as in `test_a11_797_tab_from_the_caret.py`."""
import unittest

from test_a11_909_silent_tab import Telling, tree
from test_a11_797_tab_from_the_caret import focusin, node, page, run, tab
from test_aria_hidden import HAVE
from test_lost_events import focus, key

APART, TOGETHER = (1, 2, 3, 4), (10, 10, 10, 10)


def press(t, doc='one', **extra): return key(t, name='Tab', doc=doc, **extra)
def move(t, uid=3, doc='one'): return focus(t, backendNodeId=uid, doc=doc)


class ThePassedStop(Telling):
    def passed(self, *steps):
        """The times of the focus moves marked as no stop, and of which element of the order they were heard in."""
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
