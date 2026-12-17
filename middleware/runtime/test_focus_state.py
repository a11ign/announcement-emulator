"""A11-660: three words NVDA says of a Tab stop that the prediction left out, and the page that has them (sample-suite/pages/misses/focus-state.html).

* `off screen`: a box left of the page or above it cannot be scrolled to (`predict.beyond_the_page`), though the browser scrolls towards it vertically all the same.
* `expanded`: the page's focus handler opens a list as the field takes the focus, after the tree the move is spoken from was read (`predict.state_on_focus`, from the browser's `axExpanded`).
* `selected`: Chromium selects the text of a field that a Tab reaches (`textSel`, cdp.py `Resolution`).

The rules run over made-up trees with nothing built; the replay needs the emulator's virtualenv and NVDA's source, as test_replay.py's do."""
import os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import predict
from test_round3_tab_stops import button, tree_of
from test_node_loss import node
from test_replay import HAVE, replay

RECORDING = 'misses/devtools-focus-state'
OFF = {'offscreen': True}


def box(left, top, width=80, height=20): return {'left': left, 'top': top, 'width': width, 'height': height}


def around(before, after, scrolled=False):
    """Two trees of a link: read before the move (at 1) and 200 ms after it; `before` and `after` are the link's box in each. The link is off the screen in both. A button beside it comes into view where `scrolled`."""
    return [tree_of(button(1, 'Link', state=dict(OFF), location=where), button(2, 'Beside', state=dict(OFF) if (t == 1 and scrolled) else {}), t=t) for t, where in ((1, before), (200, after))]


def decided(trees): return predict.stays_off_screen(trees, trees[0]['nodes'][1], {'t': 10, 'backendNodeId': 1})


class ABoxNoScrollReaches(unittest.TestCase):
    def test_a_box_wholly_left_of_the_page_is_off_the_screen_though_the_page_was_scrolled(self):
        trees = around(box(-9999, 0), box(-9999, 300), scrolled=True)
        self.assertTrue(decided(trees))

    def test_a_drawer_at_minus_300_with_a_box_ending_at_the_edge_is_off_the_screen(self):
        self.assertTrue(decided(around(box(-300, 0, 300), box(-300, 0, 300), scrolled=True)))

    def test_a_box_wholly_above_the_page_is_off_the_screen(self):
        self.assertTrue(decided(around(box(10, -500, 80, 20), box(10, -500, 80, 20), scrolled=True)))

    def test_a_skip_link_that_shows_itself_on_the_focus_is_on_the_screen(self):
        self.assertFalse(decided(around(box(-9999, 0), box(8, 8), scrolled=True)))

    def test_a_box_partly_outside_is_on_the_screen(self):
        """A link sliding in by a transition (A11-627 pass 7: nps.gov's skip links)."""
        self.assertFalse(decided(around(box(-9999, 0), box(-40, 8, 80, 20), scrolled=True)))
        self.assertFalse(decided(around(box(-9999, 0), box(8, -10, 80, 20), scrolled=True)))

    def test_a_box_that_was_on_the_screen_is_on_it(self):
        trees = around(box(-9999, 0), box(-9999, 0), scrolled=True)
        trees[0]['nodes'][1]['state'] = {}
        self.assertFalse(decided(trees))

    def test_a_vertical_scroll_between_the_trees_does_not_change_the_verdict(self):
        self.assertEqual(decided(around(box(-9999, 0), box(-9999, 0))), decided(around(box(-9999, 0), box(-9999, 0), scrolled=True)))
        self.assertTrue(decided(around(box(-9999, 0), box(-9999, 0))))

    def test_a_box_with_no_location_is_decided_as_before(self):
        trees = around(None, None)
        self.assertTrue(decided(trees))      # off the screen in both trees with no scroll between them
        self.assertFalse(decided(around(None, None, scrolled=True)))

    def test_the_diagnostic_says_which_rule_decided(self):
        event = {'t': 10, 'backendNodeId': 1}
        say = lambda trees: predict.decided_by(trees, trees[0]['nodes'][1], event)
        self.assertEqual(say(around(box(-9999, 0), box(-9999, 0), scrolled=True)), 'unreachable')
        self.assertEqual(say(around(None, None)), 'not scrolled')
        self.assertIsNone(say(around(None, None, scrolled=True)))
        clipped = [tree_of(button(1, 'Link', clippedBy=7, clippedShut=True), t=t) for t in (1, 200)]
        self.assertEqual(say(clipped), 'clipped')

    def test_the_geometry_diagnostic_carries_it(self):
        trees = around(box(-9999, 0), box(-9999, 0), scrolled=True)
        said = predict.focus_geometry(trees, trees[0]['nodes'][1], {'t': 10}, True)
        self.assertEqual((said['staysOffScreen'], said['decidedBy']), (True, 'unreachable'))


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
@unittest.skipUnless(os.path.exists(os.path.join(HERE, 'fixtures', RECORDING + '.jsonl.gz')), 'the recording is of sample-suite/tests/misses/focus-state.spec.ts')
class Replay(unittest.TestCase):
    """The recording is of sample-suite/tests/misses/focus-state.spec.ts. The strings are NVDA's own for these shapes (results/tab-stop-causes/README.md, results/dev-loop/README.md pass 21)."""
    @classmethod
    def setUpClass(cls):
        records = sorted(replay(RECORDING, '--no-sweeps', '--report-focus')['records'], key=lambda r: r['t'])
        cls.stops = [r['repeatFocus'] for r in records if r['kind'] == 'speech' and r['cause'] == 'focus' and r['url'].endswith('focus-state.html')]

    def test_every_stop_is_told(self): self.assertEqual(len(self.stops), 6, self.stops)
    def test_a_skip_link_that_shows_itself_on_the_focus_is_not_off_screen(self): self.assertEqual(self.stops[0], 'Skip to main content, link, focused, linked, same page')
    def test_a_filled_field_says_its_selected_text(self): self.assertEqual(self.stops[1], 'Receiving amount, edit, focused, selected 0.93')
    def test_a_search_box_the_focus_opened_is_expanded_and_not_collapsed(self): self.assertEqual(self.stops[2], 'Search tasks and forms, combo box, focused, expanded, has auto complete, editable, blank')
    def test_a_skip_link_at_minus_9999_is_off_screen(self): self.assertEqual(self.stops[3], 'Skip back to content, link, focused, linked, off screen, same page')
    def test_a_link_in_an_off_canvas_drawer_is_off_screen(self): self.assertEqual(self.stops[4], 'Menu link, link, focused, linked, off screen')
    def test_a_link_on_the_screen_is_not(self): self.assertEqual(self.stops[5], 'Last link, link, focused, linked')


if __name__ == '__main__': unittest.main()
