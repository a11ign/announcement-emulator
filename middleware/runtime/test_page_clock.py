"""A11-655: a test that moves the page's clock (`page.clock`) still has its events told, and its lost events named, in its own report. cdp.py dates an event the page's clock puts far from its receipt by the receipt,
so the `lost` and `speech` records are on the clock the test's window is."""
import os, sys, unittest
from unittest import mock

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import cdp
from test_event_time import reader, told_by
from test_lost_events import Predicting, element, focused, page_tree

NOW = 1797346217867      # the runtime's clock when the event is received, in milliseconds
YEAR = 365 * 86400000


def told(event, received=NOW):
    """What cdp.py gives the predictor when the page, whose clock a test moved, tells `event`."""
    c = reader(); c.on_tree = lambda snap: None
    with mock.patch('cdp.time.time', return_value=received / 1000): return told_by(c, event)[0]


class ALostEventOfAPageWhoseClockWasMoved(Predicting):
    def lost_time_of(self, page_time):
        self.hear(told({'e': 'focusin', 't': page_time, 'tag': 'a', 'names': ['Law']}))
        self.predictor.finish()
        return [r['t'] for r in self.lost()]

    def test_a_clock_set_into_the_past_does_not_date_the_loss(self):
        self.assertEqual(self.lost_time_of(NOW - 6 * YEAR), [NOW])

    def test_a_clock_an_hour_ahead_does_not_date_the_loss(self):
        self.assertEqual(self.lost_time_of(NOW + 3600000), [NOW])


class TheSpeechOfAPageWhoseClockWasMoved(Predicting):
    def test_it_is_dated_with_the_tree_it_was_spoken_from(self):
        spoken = []
        self.predictor.speak = lambda cause, t, *a, **k: spoken.append((cause, t)) or {'kind': 'speech', 'cause': cause, 't': t}
        self.predictor.on_snapshot(element(dict(page_tree(NOW), page=0), 'Open', 40))
        self.hear(told(focused(NOW - 6 * YEAR, 'Open', 40, **{'e': 'focusin'})))
        stats = self.predictor.finish()
        self.assertEqual((stats['focusEvents'], self.lost()), (1, []))
        self.assertEqual([c for c, _ in spoken if c == 'focus'], ['focus'])
        for _, t in spoken: self.assertLessEqual(abs(t - NOW), cdp.PAGE_CLOCK_TOLERANCE_MS)


if __name__ == '__main__': unittest.main()
