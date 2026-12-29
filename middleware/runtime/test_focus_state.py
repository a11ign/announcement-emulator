"""A11-660: what NVDA says of the six Tab stops of sample-suite/pages/misses/focus-state.html, replayed from a recording of them (fixtures/misses/devtools-focus-state.jsonl.gz).

Both fixes tried for the three words that NVDA says and the prediction leaves out were dropped by the development loop's keep rule (results/focus-state-a11-660/README.md). The recording keeps what the runtime says of these shapes
today, and where a fix is tried again it is the test that must keep passing. The replay needs the emulator's virtualenv and NVDA's source, as test_replay.py's do."""
import os, sys, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from test_replay import HAVE, replay

RECORDING = 'misses/devtools-focus-state'


@unittest.skipUnless(HAVE, "needs the emulator's virtualenv and NVDA's source (setup.sh)")
@unittest.skipUnless(os.path.exists(os.path.join(HERE, 'fixtures', RECORDING + '.jsonl.gz')), 'the recording is of sample-suite/tests/misses/focus-state.spec.ts')
class Replay(unittest.TestCase):
    """The recording is of sample-suite/tests/misses/focus-state.spec.ts. The strings are NVDA's own for these shapes (results/tab-stop-causes/README.md, results/dev-loop/README.md pass 21)."""
    @classmethod
    def setUpClass(cls):
        records = sorted(replay(RECORDING, '--no-sweeps', '--report-focus')['records'], key=lambda r: r['t'])
        moves = [r for r in records if r['kind'] == 'speech' and r['cause'] == 'focus' and r['url'].endswith('focus-state.html')]
        cls.stops = [r['repeatFocus'] for r in moves]
        cls.stepped_over = [r['tabOverride']['steppedOver']['name'] for r in moves if 'tabOverride' in r]      # (A11-797: NVDA's first Tab goes on from its caret, so the page's first stop, the skip link, is stepped over)

    def test_every_stop_is_told_but_the_first_that_the_first_tab_steps_over(self): self.assertEqual(len(self.stops), 5, self.stops)
    def test_the_skip_link_that_shows_itself_on_the_focus_is_the_stop_the_first_tab_steps_over(self): self.assertEqual(self.stepped_over, ['Skip to main content'])
    def test_a_filled_field_that_nvdas_own_tab_reached_says_no_selection(self):
        """A11-1093: NVDA's `setFocus()` selects nothing, and the fleet's NVDA 2026.3.2 says so of this very page (job fj-20261228T191326Z-1bd6fa, two boxes). `selected` was what the browser's own later Tab did."""
        self.assertEqual(self.stops[0], 'Receiving amount, edit, focused, 0.93')
    def test_a_search_box_the_focus_opened_is_expanded_and_not_collapsed(self): self.assertEqual(self.stops[1], 'Search tasks and forms, combo box, focused, expanded, has auto complete, editable, blank')
    def test_a_skip_link_at_minus_9999_is_off_screen(self): self.assertEqual(self.stops[2], 'Skip back to content, link, focused, linked, off screen, same page')
    def test_a_link_in_an_off_canvas_drawer_is_off_screen(self): self.assertEqual(self.stops[3], 'Menu link, link, focused, linked, off screen')
    def test_a_link_on_the_screen_is_not(self): self.assertEqual(self.stops[4], 'Last link, link, focused, linked')


if __name__ == '__main__': unittest.main()
